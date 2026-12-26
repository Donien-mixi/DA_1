#!/usr/bin/env python3
"""Run offline DMS Replay Evaluation & 3-Way Ablation Study (Phase 4 & Phase 6)."""

from __future__ import annotations

import argparse
import copy
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from dms.capture import OpenCVFrameSource  # noqa: E402
from dms.config import DMSConfig, load_config  # noqa: E402
from dms.evaluation import (  # noqa: E402
    ClipEvaluationResult,
    aggregate_clip_results,
    load_annotations,
    match_events_to_ground_truth,
    replay_metrics_csv,
)
from dms.geometry import GeometryExtractor  # noqa: E402
from dms.perception import MediaPipeFaceAnalyzer  # noqa: E402
from validate_manifest import validate_manifest  # noqa: E402


def _extract_video_to_metrics_csv(video_path: Path, cache_csv: Path, base_cfg: DMSConfig) -> Path:
    """Run MediaPipeFaceAnalyzer once on a raw video and cache raw metrics to CSV for fast ablations."""
    if cache_csv.exists():
        return cache_csv
    cache_csv.parent.mkdir(parents=True, exist_ok=True)
    analyzer = MediaPipeFaceAnalyzer(base_cfg.perception, base_cfg.preprocess, repo_root=REPO_ROOT)
    extractor = GeometryExtractor(base_cfg.geometry, pose_compensation_enabled=False)
    rows: List[Dict[str, object]] = []
    try:
        with OpenCVFrameSource(video_path=video_path) as src:
            while True:
                pkt = src.read()
                if pkt is None:
                    break
                obs = analyzer.analyze(pkt.frame_bgr)
                gm = extractor.extract(obs, pkt.timestamp_monotonic, pkt.width, pkt.height)
                rows.append(
                    {
                        "timestamp_monotonic": f"{pkt.timestamp_monotonic:.4f}",
                        "face_detected": "1" if gm.face_detected else "0",
                        "ear_left": f"{gm.ear_left:.4f}",
                        "ear_right": f"{gm.ear_right:.4f}",
                        "mar_raw": f"{gm.mar_raw:.4f}",
                        "pitch_deg": f"{gm.pitch_deg:.2f}",
                        "yaw_deg": f"{gm.yaw_deg:.2f}",
                        "roll_deg": f"{gm.roll_deg:.2f}",
                    }
                )
    finally:
        analyzer.close()

    with cache_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "timestamp_monotonic",
                "face_detected",
                "ear_left",
                "ear_right",
                "mar_raw",
                "pitch_deg",
                "yaw_deg",
                "roll_deg",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return cache_csv


def run_ablation(eval_cfg_path: Path, base_dms_cfg_path: Path) -> Dict[str, Any]:
    with eval_cfg_path.open("r", encoding="utf-8") as fh:
        eval_cfg = yaml.safe_load(fh)

    base_dms_cfg = load_config(base_dms_cfg_path)
    manifest_path = REPO_ROOT / eval_cfg["manifest_path"]
    ok, errors, split_counts = validate_manifest(manifest_path)
    if not ok:
        raise RuntimeError(f"Manifest failed leakage/integrity check: {errors}")

    target_split = str(eval_cfg.get("split_to_evaluate", "test")).lower()
    evaluated_types = tuple(eval_cfg.get("evaluated_event_types", ("DROWSY_EYE", "YAWN", "DISTRACTION_HEAD")))
    tolerance_sec = float(eval_cfg.get("tolerance_sec", 1.5))
    fp_merge_sec = float(eval_cfg.get("fp_merge_window_sec", 3.0))
    data_root = manifest_path.parent.parent

    clips: List[Dict[str, str]] = []
    with manifest_path.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if row["split"].strip().lower() == target_split:
                clips.append(row)

    if not clips:
        raise RuntimeError(f"No clips found for split='{target_split}' in {manifest_path}")

    summary: Dict[str, Any] = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "manifest": str(manifest_path.relative_to(REPO_ROOT)),
        "split": target_split,
        "split_counts": split_counts,
        "modes": {},
    }

    for mode_spec in eval_cfg["ablation_modes"]:
        mode_name = str(mode_spec["name"])
        mode_cfg = copy.deepcopy(base_dms_cfg)
        mode_cfg.calibration.enabled = bool(mode_spec["calibration_enabled"])
        mode_cfg.events.mode = str(mode_spec["events_mode"])
        pose_comp = bool(mode_spec.get("pose_compensation_enabled", False))

        clip_results: List[ClipEvaluationResult] = []
        by_lighting: Dict[str, List[ClipEvaluationResult]] = defaultdict(list)
        by_glasses: Dict[str, List[ClipEvaluationResult]] = defaultdict(list)

        for row in clips:
            clip_id = row["clip_id"].strip()
            src_path = data_root / row["source_relpath"].strip()
            ann_path = data_root / row["annotation_relpath"].strip()

            if src_path.suffix.lower() != ".csv":
                cache_csv = REPO_ROOT / "data" / "processed" / "video_cache" / f"{clip_id}.csv"
                metrics_csv = _extract_video_to_metrics_csv(src_path, cache_csv, base_dms_cfg)
            else:
                metrics_csv = src_path

            gt_events = load_annotations(ann_path)
            pred_events = replay_metrics_csv(
                metrics_csv,
                mode_cfg,
                pose_compensation_enabled=pose_comp,
                session_id=f"{mode_name}_{clip_id}",
            )
            tp, fn, fp, latencies, per_type = match_events_to_ground_truth(
                pred_events,
                gt_events,
                tolerance_sec=tolerance_sec,
                fp_merge_window_sec=fp_merge_sec,
                evaluated_types=evaluated_types,
            )
            cres = ClipEvaluationResult(
                clip_id=clip_id,
                subject_id=row["subject_id"].strip(),
                lighting=row["lighting"].strip(),
                glasses=row["glasses"].strip(),
                duration_sec=float(row["duration_sec"]),
                tp=tp,
                fn=fn,
                fp=fp,
                latencies_sec=latencies,
                per_type=per_type,
            )
            clip_results.append(cres)
            by_lighting[cres.lighting].append(cres)
            by_glasses[cres.glasses].append(cres)

        summary["modes"][mode_name] = {
            "description": str(mode_spec.get("description", mode_name)),
            "overall": aggregate_clip_results(clip_results),
            "by_lighting": {k: aggregate_clip_results(v) for k, v in sorted(by_lighting.items())},
            "by_glasses": {k: aggregate_clip_results(v) for k, v in sorted(by_glasses.items())},
        }

    out_dir = REPO_ROOT / eval_cfg.get("output_dir", "benchmarks/results")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ablation_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_ablation_csv_and_md(summary, out_dir)
    return summary


def _write_ablation_csv_and_md(summary: Dict[str, Any], out_dir: Path) -> None:
    csv_path = out_dir / "ablation_summary.csv"
    md_path = out_dir / "ablation_report.md"

    rows = []
    md_lines = [
        "# Kết quả Đánh giá Định lượng & Ablation Study (Phase 4 — PC Replay)",
        "",
        f"- **Manifest:** `{summary['manifest']}` (Split đánh giá khóa: `{summary['split']}`, tách `subject-disjoint`)",
        f"- **Thời điểm chạy:** `{summary['generated_at']}`",
        "",
        "## 1. Bảng So sánh Ablation Study (Tổng hợp)",
        "",
        "| Cấu hình | Mô tả | Clips | Tổng phút | Event Recall (%) | Precision (%) | FPR / giờ | Latency p50 (s) | Latency p95 (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]

    for mode_name, mdata in summary["modes"].items():
        ov = mdata["overall"]
        rows.append(
            {
                "mode": mode_name,
                "description": mdata["description"],
                "clips": ov["clips"],
                "total_minutes": ov["total_minutes"],
                "tp": ov["tp"],
                "fn": ov["fn"],
                "fp": ov["fp"],
                "event_recall_pct": round(ov["event_recall"] * 100.0, 2),
                "precision_pct": round(ov["precision"] * 100.0, 2),
                "fpr_per_hour": ov["fpr_per_hour"],
                "latency_p50_sec": ov["latency_p50_sec"],
                "latency_p95_sec": ov["latency_p95_sec"],
            }
        )
        md_lines.append(
            f"| `{mode_name}` | {mdata['description']} | {ov['clips']} | {ov['total_minutes']:.1f} | "
            f"**{ov['event_recall']*100:.1f}%** | {ov['precision']*100:.1f}% | **{ov['fpr_per_hour']:.2f}** | "
            f"{ov['latency_p50_sec']:.2f} | {ov['latency_p95_sec']:.2f} |"
        )

    md_lines.extend(["", "## 2. Phân tầng Điều kiện (Cấu hình Đề xuất `proposed_adaptive`)", ""])
    prop = summary["modes"].get("proposed_adaptive")
    if prop:
        md_lines.extend(
            [
                "| Phân tầng | Nhóm | Clips | Event Recall (%) | FPR / giờ | Latency p50 (s) |",
                "|---|---|---:|---:|---:|---:|",
            ]
        )
        for group_name, buckets in (("Ánh sáng", prop["by_lighting"]), ("Kính", prop["by_glasses"])):
            for bname, bov in buckets.items():
                md_lines.append(
                    f"| {group_name} | `{bname}` | {bov['clips']} | {bov['event_recall']*100:.1f}% | "
                    f"{bov['fpr_per_hour']:.2f} | {bov['latency_p50_sec']:.2f} |"
                )

    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run DA_1 offline replay evaluation & Ablation Study.")
    parser.add_argument("--config", default="configs/evaluation.yaml")
    parser.add_argument("--dms-config", default="configs/dev_pc.yaml")
    args = parser.parse_args()

    eval_cfg = Path(args.config)
    dms_cfg = Path(args.dms_config)
    if not eval_cfg.is_absolute():
        eval_cfg = REPO_ROOT / eval_cfg
    if not dms_cfg.is_absolute():
        dms_cfg = REPO_ROOT / dms_cfg

    summary = run_ablation(eval_cfg, dms_cfg)
    prop = summary["modes"]["proposed_adaptive"]["overall"]
    base = summary["modes"]["baseline_frame_count"]["overall"]
    print(
        f"EVAL_OK | baseline(Recall={base['event_recall']*100:.1f}%, FPR/h={base['fpr_per_hour']:.2f}) -> "
        f"proposed(Recall={prop['event_recall']*100:.1f}%, FPR/h={prop['fpr_per_hour']:.2f}, "
        f"lat_p50={prop['latency_p50_sec']:.2f}s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
