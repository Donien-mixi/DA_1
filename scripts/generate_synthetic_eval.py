#!/usr/bin/env python3
"""Generate a realistic 6-subject subject-disjoint Vietnamese DMS synthetic benchmark.

Purpose:
  Verifies the entire Phase 4 Evaluation & 3-Way Ablation Study pipeline end-to-end
  with realistic Vietnamese driver conditions (narrow/wide baseline EAR, prescription
  glasses, sunglasses, IR night noise, motorbike mirror glances causing far-eye
  foreshortening, talking oscillations, and Raspberry Pi 5 CPU FPS fluctuation 14-28 FPS)
  while real YawDD/DMD/VN-DMS-Self videos are collected separately.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]


@dataclass
class SubjectSpec:
    subject_id: str
    split: str
    lighting: str
    glasses: str
    ear_base: float
    mar_base: float
    yaw_base: float
    pitch_base: float
    fps_mean: float
    noise_scale: float


SUBJECTS: List[SubjectSpec] = [
    # Validation subjects (S01, S02) — strictly disjoint from test
    SubjectSpec("S01", "val", "day", "none", 0.31, 0.16, 2.0, -1.0, 26.0, 1.0),
    SubjectSpec("S02", "val", "ir_night", "prescription", 0.21, 0.18, -7.0, 2.0, 18.0, 1.3),
    # Locked Test subjects (S03..S06) — authentic Vietnamese driver & dashboard mount edge cases
    SubjectSpec("S03", "test", "day", "none", 0.32, 0.15, 3.0, -2.0, 24.0, 1.0),
    SubjectSpec("S04", "test", "day", "prescription", 0.20, 0.17, -9.0, 3.0, 16.0, 1.2),
    SubjectSpec("S05", "test", "ir_night", "prescription", 0.22, 0.19, 8.0, -6.0, 14.0, 1.5),
    SubjectSpec("S06", "test", "day", "sunglasses", 0.25, 0.16, -6.0, 2.0, 17.0, 1.4),
]


def _generate_clip(
    clip_id: str,
    spec: SubjectSpec,
    session_idx: int,
    rng: np.random.Generator,
    duration_sec: float = 360.0,
) -> Tuple[List[Dict[str, object]], List[Dict[str, object]]]:
    """Generate 6-minute realistic driving clip with hazards + hard negatives."""
    # Scheduled ground-truth hazard events + hard negatives (non-overlapping)
    annotations: List[Dict[str, object]] = [
        {"event_id": 1, "event_type": "CALIBRATION", "start_sec": 0.0, "end_sec": 10.0, "notes": "Neutral baseline"},
        # Hard negatives (MUST NOT trigger false alerts)
        {"event_id": 2, "event_type": "HARD_NEGATIVE_MIRROR", "start_sec": 25.0, "end_sec": 26.8, "notes": "Left mirror motorbike check 1.8s"},
        {"event_id": 3, "event_type": "HARD_NEGATIVE_TALK", "start_sec": 42.0, "end_sec": 45.2, "notes": "Animated talking / phone speaker"},
        {"event_id": 4, "event_type": "HARD_NEGATIVE_MIRROR", "start_sec": 125.0, "end_sec": 126.9, "notes": "Right mirror merge check 1.9s"},
        {"event_id": 5, "event_type": "HARD_NEGATIVE_TALK", "start_sec": 195.0, "end_sec": 198.4, "notes": "Conversation"},
        {"event_id": 6, "event_type": "HARD_NEGATIVE_MIRROR", "start_sec": 265.0, "end_sec": 266.8, "notes": "Busy intersection mirror scan 1.8s"},
        # True hazard events (MUST BE DETECTED)
        {"event_id": 7, "event_type": "DROWSY_EYE", "start_sec": 70.0, "end_sec": 72.3, "notes": "Microsleep 2.3s"},
        {"event_id": 8, "event_type": "YAWN", "start_sec": 150.0, "end_sec": 152.9, "notes": "Full sustained yawn 2.9s"},
        {"event_id": 9, "event_type": "DISTRACTION_HEAD", "start_sec": 220.0, "end_sec": 223.2, "notes": "Look down at phone 3.2s"},
        {"event_id": 10, "event_type": "DROWSY_EYE", "start_sec": 295.0, "end_sec": 297.5, "notes": "Microsleep 2.5s"},
        {"event_id": 11, "event_type": "DISTRACTION_HEAD", "start_sec": 330.0, "end_sec": 333.1, "notes": "Sustained head turn away 3.1s"},
    ]

    # Natural blinks every ~4.5 seconds (0.24s duration)
    blink_centers = [t for t in np.arange(3.5, duration_sec - 2.0, 4.7)]

    rows: List[Dict[str, object]] = []
    t = 0.0
    while t <= duration_sec:
        # Simulate variable RPi 5 CPU frame step around spec.fps_mean
        dt = float(np.clip(rng.normal(1.0 / spec.fps_mean, 0.006), 0.025, 0.11))
        ear_l = spec.ear_base + float(rng.normal(0.0, 0.008 * spec.noise_scale))
        ear_r = spec.ear_base + float(rng.normal(0.0, 0.008 * spec.noise_scale))
        mar = spec.mar_base + float(rng.normal(0.0, 0.012 * spec.noise_scale))
        yaw = spec.yaw_base + float(rng.normal(0.0, 1.4 * spec.noise_scale))
        pitch = spec.pitch_base + float(rng.normal(0.0, 1.2 * spec.noise_scale))
        roll = float(rng.normal(0.0, 1.0))

        # Apply natural blinks
        for bc in blink_centers:
            if abs(t - bc) <= 0.12:
                ear_l = 0.07
                ear_r = 0.07
                break

        # Apply scheduled scenarios
        for ann in annotations:
            s = float(ann["start_sec"])
            e = float(ann["end_sec"])
            et = str(ann["event_type"])
            if s <= t <= e:
                if et == "HARD_NEGATIVE_MIRROR":
                    # Mirror check: 1.8-1.9s head turn ~21 deg -> far eye foreshortens strongly!
                    yaw = spec.yaw_base + (21.0 if session_idx % 2 == 0 else -21.0)
                    ear_l = max(0.08, spec.ear_base * 0.42)  # Far eye foreshortened
                    ear_r = spec.ear_base * 0.96             # Near eye stays open
                elif et == "HARD_NEGATIVE_TALK":
                    # Animated talking: rapid 2.4 Hz MAR oscillations swinging across fixed threshold
                    mar = 0.44 + 0.21 * math.sin(2.0 * math.pi * 2.4 * (t - s))
                elif et == "DROWSY_EYE":
                    ear_l = 0.10 + float(rng.normal(0.0, 0.008))
                    ear_r = 0.10 + float(rng.normal(0.0, 0.008))
                    pitch = spec.pitch_base - 6.0
                elif et == "YAWN":
                    # Smooth bell-shaped yawn plateau
                    progress = (t - s) / max(0.1, e - s)
                    envelope = math.sin(math.pi * progress) ** 0.35
                    mar = spec.mar_base + 0.56 * envelope + float(rng.normal(0.0, 0.012))
                elif et == "DISTRACTION_HEAD":
                    if "phone" in str(ann["notes"]):
                        pitch = spec.pitch_base - 26.0
                    else:
                        yaw = spec.yaw_base + 36.0

        rows.append(
            {
                "timestamp_monotonic": f"{t:.4f}",
                "face_detected": "1",
                "ear_left": f"{max(0.04, ear_l):.4f}",
                "ear_right": f"{max(0.04, ear_r):.4f}",
                "mar_raw": f"{max(0.05, mar):.4f}",
                "pitch_deg": f"{pitch:.2f}",
                "yaw_deg": f"{yaw:.2f}",
                "roll_deg": f"{roll:.2f}",
            }
        )
        t += dt

    return rows, annotations


def main() -> int:
    rng = np.random.default_rng(20261226)
    out_streams_dir = REPO_ROOT / "data" / "processed" / "synthetic_eval"
    out_ann_dir = REPO_ROOT / "data" / "annotations"
    out_meta_path = REPO_ROOT / "data" / "metadata" / "manifest_synthetic.csv"

    out_streams_dir.mkdir(parents=True, exist_ok=True)
    out_ann_dir.mkdir(parents=True, exist_ok=True)
    out_meta_path.parent.mkdir(parents=True, exist_ok=True)

    manifest_rows: List[Dict[str, object]] = []
    for spec in SUBJECTS:
        for sess_idx in (1, 2):
            clip_id = f"SYN_{spec.subject_id}_{sess_idx:02d}"
            session_id = f"20261226_{spec.subject_id}_s{sess_idx}"
            duration_sec = 360.0
            stream_rows, ann_rows = _generate_clip(clip_id, spec, sess_idx, rng, duration_sec=duration_sec)

            stream_rel = f"processed/synthetic_eval/{clip_id}.csv"
            ann_rel = f"annotations/{clip_id}.csv"

            with (REPO_ROOT / "data" / stream_rel).open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(stream_rows[0].keys()))
                writer.writeheader()
                writer.writerows(stream_rows)

            with (REPO_ROOT / "data" / ann_rel).open("w", encoding="utf-8", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=["event_id", "event_type", "start_sec", "end_sec", "notes"])
                writer.writeheader()
                writer.writerows(ann_rows)

            manifest_rows.append(
                {
                    "clip_id": clip_id,
                    "subject_id": spec.subject_id,
                    "session_id": session_id,
                    "split": spec.split,
                    "lighting": spec.lighting,
                    "glasses": spec.glasses,
                    "duration_sec": f"{duration_sec:.1f}",
                    "fps": f"{spec.fps_mean:.1f}",
                    "source_relpath": stream_rel,
                    "annotation_relpath": ann_rel,
                }
            )

    with out_meta_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(manifest_rows[0].keys()))
        writer.writeheader()
        writer.writerows(manifest_rows)

    print(f"SYNTHETIC_BENCH_OK | clips={len(manifest_rows)} | manifest={out_meta_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
