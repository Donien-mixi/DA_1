#!/usr/bin/env python3
"""Prepare subject-disjoint manifest and DA_1 timestamp annotations from extracted DMD OpenLABEL JSONs."""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import cv2

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from validate_manifest import validate_manifest  # noqa: E402

# Strict subject-disjoint split across the 13 DMD drivers:
# 4 subjects -> val (for tuning), 9 subjects -> test (locked final evaluation)
VAL_SUBJECTS = {"DMD_gA_1", "DMD_gA_5", "DMD_gB_6", "DMD_gB_7"}


def _parse_subject_and_session(json_path: Path) -> Tuple[str, str]:
    # Example: gA_1_s5_2019-03-14T14;26;17+01;00_rgb_ann_drowsiness.json
    stem = json_path.name.replace("_rgb_ann_drowsiness.json", "")
    m = re.match(r"^(g[A-Z])_(\d+)_(s\d+)_(.+)$", stem)
    if not m:
        return f"DMD_{stem[:8]}", stem
    group, num, sess, ts = m.groups()
    subject_id = f"DMD_{group}_{num}"
    session_id = f"{subject_id}_{sess}_{ts[:10]}"
    return subject_id, session_id


def _detect_glasses_from_openlabel(ol: Dict) -> str:
    # Check OpenLABEL objects/contexts metadata if glasses attribute exists
    raw_txt = json.dumps(ol.get("objects", {}), ensure_ascii=False).lower()
    if "sunglasses" in raw_txt:
        return "sunglasses"
    if "glasses" in raw_txt and '"glasses": false' not in raw_txt and "no_glasses" not in raw_txt:
        return "prescription"
    return "unknown"


def main() -> int:
    dmd_root = REPO_ROOT / "data" / "raw" / "dmd" / "extracted"
    if not dmd_root.exists():
        print(f"ERROR: DMD extracted directory not found: {dmd_root}")
        return 1

    ann_dir = REPO_ROOT / "data" / "annotations"
    ann_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = REPO_ROOT / "data" / "metadata" / "manifest_dmd.csv"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    json_files = sorted(dmd_root.rglob("*_rgb_ann_drowsiness.json"))
    if not json_files:
        print("ERROR: No *_rgb_ann_drowsiness.json files found.")
        return 1

    manifest_rows: List[Dict[str, object]] = []
    seen_clip_ids: Dict[str, int] = {}
    total_drowsy = 0
    total_yawn = 0

    for jf in json_files:
        mp4_path = Path(str(jf).replace("_ann_drowsiness.json", "_face.mp4"))
        if not mp4_path.exists():
            print(f"WARN: missing face video for {jf.name}, skipping.")
            continue

        cap = cv2.VideoCapture(str(mp4_path))
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
        n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        cap.release()
        duration_sec = n_frames / fps

        subject_id, session_id = _parse_subject_and_session(jf)
        idx = seen_clip_ids.get(subject_id, 0) + 1
        seen_clip_ids[subject_id] = idx
        clip_id = f"{subject_id}_{idx:02d}"
        split = "val" if subject_id in VAL_SUBJECTS else "test"

        data = json.loads(jf.read_text(encoding="utf-8"))
        ol = data.get("openlabel", data)
        glasses = _detect_glasses_from_openlabel(ol)

        ann_rows: List[Dict[str, object]] = [
            {"event_id": 1, "event_type": "CALIBRATION", "start_sec": 0.0, "end_sec": 8.0, "notes": "Initial baseline"}
        ]
        ev_id = 2

        for action in ol.get("actions", {}).values():
            atype = str(action.get("type", ""))
            for iv in action.get("frame_intervals", []):
                f_start = int(iv["frame_start"])
                f_end = int(iv["frame_end"])
                s_sec = f_start / fps
                e_sec = (f_end + 1) / fps
                dur = e_sec - s_sec

                # Skip events occurring inside initial 8s calibration window
                if e_sec <= 8.5:
                    continue

                if atype == "eyes_state/close" and dur >= 1.5:
                    ann_rows.append(
                        {
                            "event_id": ev_id,
                            "event_type": "DROWSY_EYE",
                            "start_sec": round(s_sec, 3),
                            "end_sec": round(e_sec, 3),
                            "notes": f"dmd_eyes_close_{dur:.2f}s",
                        }
                    )
                    ev_id += 1
                    total_drowsy += 1
                elif atype == "yawning/Yawning without hand" and dur >= 1.5:
                    ann_rows.append(
                        {
                            "event_id": ev_id,
                            "event_type": "YAWN",
                            "start_sec": round(s_sec, 3),
                            "end_sec": round(e_sec, 3),
                            "notes": f"dmd_yawn_no_hand_{dur:.2f}s",
                        }
                    )
                    ev_id += 1
                    total_yawn += 1

        ann_rel = f"annotations/{clip_id}.csv"
        with (REPO_ROOT / "data" / ann_rel).open("w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["event_id", "event_type", "start_sec", "end_sec", "notes"])
            w.writeheader()
            w.writerows(ann_rows)

        src_rel = str(mp4_path.relative_to(REPO_ROOT / "data")).replace("\\", "/")
        manifest_rows.append(
            {
                "clip_id": clip_id,
                "subject_id": subject_id,
                "session_id": f"{session_id}_{idx:02d}",
                "split": split,
                "lighting": "day",
                "glasses": glasses,
                "duration_sec": f"{duration_sec:.2f}",
                "fps": f"{fps:.2f}",
                "source_relpath": src_rel,
                "annotation_relpath": ann_rel,
            }
        )

    with manifest_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(manifest_rows[0].keys()))
        w.writeheader()
        w.writerows(manifest_rows)

    ok, errors, counts = validate_manifest(manifest_path)
    if not ok:
        print(f"ERROR: Generated DMD manifest failed validation: {errors}")
        return 1

    print(
        f"DMD_MANIFEST_OK | clips={len(manifest_rows)} | splits={counts} | "
        f"drowsy_events={total_drowsy} | yawn_events={total_yawn}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
