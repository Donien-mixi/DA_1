#!/usr/bin/env python3
"""Parallel MediaPipe Face Landmarker feature extraction for real DMD and YawDD videos.

Caches per-frame raw geometry metrics to `data/processed/` (gitignored) so repeated
Ablation Study runs execute in <2 seconds. Uses stride=2 (~15 FPS effective cadence,
matching real Raspberry Pi 5 CPU operating speed with exact monotonic timestamps).
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))


def _worker_extract(task: Tuple[str, str, str, int]) -> Tuple[str, int, float]:
    clip_id, video_str, cache_str, stride = task
    video_path = Path(video_str)
    cache_csv = Path(cache_str)
    if cache_csv.exists() and cache_csv.stat().st_size > 100:
        return clip_id, -1, 0.0

    import cv2
    from dms.config import load_config
    from dms.geometry import GeometryExtractor
    from dms.perception import MediaPipeFaceAnalyzer

    t0 = time.perf_counter()
    cfg = load_config(REPO_ROOT / "configs" / "dev_pc.yaml")
    analyzer = MediaPipeFaceAnalyzer(cfg.perception, cfg.preprocess, repo_root=REPO_ROOT)
    extractor = GeometryExtractor(cfg.geometry, pose_compensation_enabled=False)

    cap = cv2.VideoCapture(str(video_path))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    rows: List[Dict[str, object]] = []
    f_idx = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok or frame is None:
                break
            if f_idx % stride == 0:
                ts = f_idx / fps
                h, w = frame.shape[:2]
                obs = analyzer.analyze(frame)
                gm = extractor.extract(obs, ts, w, h)
                rows.append(
                    {
                        "timestamp_monotonic": f"{ts:.4f}",
                        "face_detected": "1" if gm.face_detected else "0",
                        "ear_left": f"{gm.ear_left:.4f}",
                        "ear_right": f"{gm.ear_right:.4f}",
                        "mar_raw": f"{gm.mar_raw:.4f}",
                        "pitch_deg": f"{gm.pitch_deg:.2f}",
                        "yaw_deg": f"{gm.yaw_deg:.2f}",
                        "roll_deg": f"{gm.roll_deg:.2f}",
                    }
                )
            f_idx += 1
    finally:
        cap.release()
        analyzer.close()

    cache_csv.parent.mkdir(parents=True, exist_ok=True)
    with cache_csv.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(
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
        w.writeheader()
        w.writerows(rows)

    return clip_id, len(rows), time.perf_counter() - t0


def _select_balanced_yawdd_videos(yawdd_root: Path, per_gender: int = 4) -> List[Tuple[str, Path]]:
    """Select balanced Female + Male triplets (Normal, Talking, Yawning) covering glasses/sunglasses."""
    selected: List[Tuple[str, Path]] = []
    for gender_folder, gender_tag in (
        ("Female_mirror", "Female"),
        ("Male_mirror Avi Videos", "Male"),
    ):
        gdir = yawdd_root / "YawDD dataset" / "Mirror" / gender_folder
        if not gdir.exists():
            continue
        by_subj: Dict[str, Dict[str, Path]] = {}
        for vp in sorted(gdir.glob("*.avi")):
            m = re.match(
                r"^(\d+)-(Female|Male)(NoGlasses|Glasses|SunGlasses)-(Normal|Talking|Yawning)",
                vp.name,
                flags=re.IGNORECASE,
            )
            if not m:
                continue
            num, gen, glasses, lbl = m.groups()
            key = f"YAWDD_{gen}_{num}_{glasses.lower()}"
            by_subj.setdefault(key, {})[lbl.capitalize()] = vp

        # Prefer subjects with glasses/sunglasses + none for diversity
        picked_subjects = 0
        ordered_keys = sorted(
            by_subj.keys(),
            key=lambda k: (0 if "glasses" in k else 1, k),
        )
        for key in ordered_keys:
            trip = by_subj[key]
            if all(lbl in trip for lbl in ("Normal", "Talking", "Yawning")):
                for lbl in ("Normal", "Talking", "Yawning"):
                    selected.append((f"{key}_{lbl}", trip[lbl]))
                picked_subjects += 1
                if picked_subjects >= per_gender:
                    break
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description="Parallel MediaPipe feature extraction for DMD and YawDD.")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--stride", type=int, default=2, help="Process every Nth frame (2 => ~15 FPS)")
    parser.add_argument("--dmd-split", default="all", choices=["all", "val", "test"])
    parser.add_argument("--yawdd-per-gender", type=int, default=4)
    args = parser.parse_args()

    tasks: List[Tuple[str, str, str, int]] = []

    # 1) DMD clips from manifest_dmd.csv
    dmd_manifest = REPO_ROOT / "data" / "metadata" / "manifest_dmd.csv"
    if dmd_manifest.exists():
        dmd_cache = REPO_ROOT / "data" / "processed" / "video_cache"
        with dmd_manifest.open("r", encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if args.dmd_split != "all" and row["split"].strip().lower() != args.dmd_split:
                    continue
                cid = row["clip_id"].strip()
                vpath = REPO_ROOT / "data" / row["source_relpath"].strip()
                tasks.append((cid, str(vpath), str(dmd_cache / f"{cid}.csv"), args.stride))

    # 2) Balanced YawDD Mirror triplets
    yawdd_root = REPO_ROOT / "data" / "raw" / "yawdd" / "extracted"
    yawdd_selected = _select_balanced_yawdd_videos(yawdd_root, per_gender=args.yawdd_per_gender)
    yawdd_cache = REPO_ROOT / "data" / "processed" / "yawdd_cache"
    for cid, vpath in yawdd_selected:
        tasks.append((cid, str(vpath), str(yawdd_cache / f"{cid}.csv"), args.stride))

    print(f"Starting parallel MediaPipe extraction: {len(tasks)} clips | workers={args.workers} | stride={args.stride}", flush=True)
    t_all = time.perf_counter()
    done = 0
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(_worker_extract, t): t[0] for t in tasks}
        for fut in as_completed(futs):
            cid, n_rows, sec = fut.result()
            done += 1
            status = "CACHED" if n_rows == -1 else f"{n_rows} frames in {sec:.1f}s"
            print(f"[{done:02d}/{len(tasks):02d}] {cid}: {status}", flush=True)

    print(f"EXTRACT_ALL_DONE | clips={len(tasks)} | wall_time={time.perf_counter()-t_all:.1f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
