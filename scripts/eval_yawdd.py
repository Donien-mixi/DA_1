#!/usr/bin/env python3
"""Clip-level Yawning vs Talking/Normal evaluation on real YawDD Mirror videos."""

from __future__ import annotations

import copy
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from dms.config import load_config  # noqa: E402
from dms.evaluation import replay_metrics_csv  # noqa: E402
from eval_replay import _extract_video_to_metrics_csv  # noqa: E402


def _parse_yawdd_meta(video_path: Path) -> Dict[str, str]:
    name = video_path.name
    # Example: 15-FemaleGlasses-Talking.avi or 10-MaleNoGlasses-Yawning.avi
    m = re.match(r"^(\d+)-(Female|Male)(NoGlasses|Glasses|SunGlasses)-(Normal|Talking|Yawning)", name, flags=re.IGNORECASE)
    if not m:
        return {"subject_id": video_path.stem, "glasses": "unknown", "label": "Unknown"}
    num, gender, glasses_raw, label = m.groups()
    g_map = {"noglasses": "none", "glasses": "prescription", "sunglasses": "sunglasses"}
    return {
        "subject_id": f"YAWDD_{gender}_{num}",
        "glasses": g_map.get(glasses_raw.lower(), "unknown"),
        "label": label.capitalize(),
    }


def main() -> int:
    cache_dir = REPO_ROOT / "data" / "processed" / "yawdd_cache"
    cached_csvs = sorted(cache_dir.glob("*.csv"))
    if not cached_csvs:
        print(f"ERROR: No cached YawDD CSVs found under {cache_dir}. Run scripts/extract_public_metrics.py first.")
        return 1

    base_cfg = load_config(REPO_ROOT / "configs" / "dev_pc.yaml")
    clip_records: List[Dict[str, Any]] = []
    for cpath in cached_csvs:
        # Format: YAWDD_Female_15_glasses_Talking.csv
        m = re.match(r"^(YAWDD_(?:Female|Male)_\d+)_([a-z]+)_(Normal|Talking|Yawning)$", cpath.stem, flags=re.IGNORECASE)
        if not m:
            continue
        subj, g_raw, lbl = m.groups()
        g_map = {"noglasses": "none", "glasses": "prescription", "sunglasses": "sunglasses"}
        clip_records.append(
            {
                "clip_id": cpath.stem,
                "subject_id": subj,
                "glasses": g_map.get(g_raw.lower(), "unknown"),
                "label": lbl.capitalize(),
                "cache_csv": cpath,
            }
        )

    # Compare fixed_monotonic vs proposed_adaptive on real YawDD clips
    # Note: YawDD clips are short (~15-35s), so use fast 3.5s calibration window for YawDD evaluation
    modes = [
        ("fixed_monotonic", False, "fixed_monotonic", False),
        ("proposed_adaptive", True, "proposed_adaptive", True),
    ]

    out_summary: Dict[str, Any] = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_clips": len(clip_records),
        "modes": {},
    }

    md_lines = [
        "# Kết quả Kiểm thử Ngáp vs Nói chuyện trên Tập Công khai thật YawDD (Mirror)",
        "",
        f"- **Số lượng clip thật:** {len(clip_records)} clips (gồm `Normal`, `Talking`, `Yawning`; cả Không kính, Kính cận, Kính râm)",
        f"- **Thời điểm chạy:** `{out_summary['generated_at']}`",
        "",
        "| Cấu hình | Yawning Recall (Clip) | Talking False Positive Rate | Normal False Positive Rate | Tổng FP trên clip không ngáp |",
        "|---|---:|---:|---:|---:|",
    ]

    for mode_name, cal_on, ev_mode, pose_comp in modes:
        cfg = copy.deepcopy(base_cfg)
        cfg.calibration.enabled = cal_on
        cfg.calibration.duration_sec = 3.0
        cfg.calibration.min_valid_samples = 25
        cfg.calibration.timeout_sec = 6.0
        cfg.events.mode = ev_mode

        stats = {
            "Yawning": {"total": 0, "yawn_detected": 0},
            "Talking": {"total": 0, "yawn_detected": 0},
            "Normal": {"total": 0, "yawn_detected": 0},
        }
        for rec in clip_records:
            lbl = rec["label"]
            if lbl not in stats:
                continue
            stats[lbl]["total"] += 1
            evs = replay_metrics_csv(rec["cache_csv"], cfg, pose_compensation_enabled=pose_comp, session_id=rec["clip_id"])
            if any(e.event_type == "YAWN" for e in evs):
                stats[lbl]["yawn_detected"] += 1

        yawn_recall = stats["Yawning"]["yawn_detected"] / max(1, stats["Yawning"]["total"])
        talk_fpr = stats["Talking"]["yawn_detected"] / max(1, stats["Talking"]["total"])
        norm_fpr = stats["Normal"]["yawn_detected"] / max(1, stats["Normal"]["total"])
        neg_fp = stats["Talking"]["yawn_detected"] + stats["Normal"]["yawn_detected"]

        out_summary["modes"][mode_name] = {
            "stats": stats,
            "yawning_clip_recall": round(yawn_recall, 4),
            "talking_clip_fpr": round(talk_fpr, 4),
            "normal_clip_fpr": round(norm_fpr, 4),
            "non_yawn_fp_clips": neg_fp,
        }
        md_lines.append(
            f"| `{mode_name}` | **{yawn_recall*100:.1f}%** ({stats['Yawning']['yawn_detected']}/{stats['Yawning']['total']}) | "
            f"**{talk_fpr*100:.1f}%** ({stats['Talking']['yawn_detected']}/{stats['Talking']['total']}) | "
            f"{norm_fpr*100:.1f}% ({stats['Normal']['yawn_detected']}/{stats['Normal']['total']}) | {neg_fp} |"
        )

    out_dir = REPO_ROOT / "benchmarks" / "results" / "yawdd"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "yawdd_summary.json").write_text(json.dumps(out_summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (out_dir / "yawdd_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    p = out_summary["modes"]["proposed_adaptive"]
    print(
        f"YAWDD_EVAL_OK | clips={len(clip_records)} | proposed(YawnRecall={p['yawning_clip_recall']*100:.1f}%, "
        f"TalkFPR={p['talking_clip_fpr']*100:.1f}%, NormFPR={p['normal_clip_fpr']*100:.1f}%)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
