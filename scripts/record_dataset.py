#!/usr/bin/env python3
"""Interactive video & draft-annotation recorder for VN-DMS-Self (works on PC webcam & RPi 5)."""

from __future__ import annotations

import argparse
import csv
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import cv2

REPO_ROOT = Path(__file__).resolve().parents[1]

KEY_EVENT_MAP: Dict[int, str] = {
    ord("1"): "DROWSY_EYE",
    ord("2"): "YAWN",
    ord("3"): "DISTRACTION_HEAD",
    ord("4"): "HARD_NEGATIVE_MIRROR",
    ord("5"): "HARD_NEGATIVE_TALK",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Record VN-DMS-Self clip with live hotkey event tagging.")
    parser.add_argument("--subject", required=True, help="Anonymous subject ID (e.g. S01)")
    parser.add_argument("--lighting", default="day", choices=["day", "backlit", "ir_night"])
    parser.add_argument("--glasses", default="none", choices=["none", "prescription", "sunglasses"])
    parser.add_argument("--device", type=int, default=0)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--fps", type=float, default=30.0)
    args = parser.parse_args()

    ts_tag = datetime.now().strftime("%Y%m%d_%H%M%S")
    clip_id = f"VN_{args.subject}_{ts_tag}"
    out_video = REPO_ROOT / "data" / "raw" / "vn_self" / f"{clip_id}.mp4"
    out_ann = REPO_ROOT / "data" / "annotations" / f"{clip_id}.csv"
    out_video.parent.mkdir(parents=True, exist_ok=True)
    out_ann.parent.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(args.device)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    cap.set(cv2.CAP_PROP_FPS, args.fps)
    if not cap.isOpened():
        print(f"ERROR: Could not open camera device {args.device}")
        return 1

    writer = cv2.VideoWriter(str(out_video), cv2.VideoWriter_fourcc(*"mp4v"), args.fps, (args.width, args.height))
    start_ts = time.monotonic()
    annotations: List[Dict[str, object]] = [
        {"event_id": 1, "event_type": "CALIBRATION", "start_sec": 0.0, "end_sec": 10.0, "notes": "Initial neutral posture"}
    ]
    active_type: Optional[str] = None
    active_start: float = 0.0

    print("Recording started. Hotkeys: [1] DROWSY_EYE [2] YAWN [3] DISTRACTION [4] MIRROR [5] TALK [0] END_TAG [q] STOP")
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            elapsed = time.monotonic() - start_ts
            writer.write(frame)

            preview = frame.copy()
            tag_text = f"REC {elapsed:6.1f}s | Active Tag: {active_type or 'NONE'}"
            cv2.putText(preview, tag_text, (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)
            cv2.imshow("DA_1 Dataset Recorder (q to stop)", preview)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key in KEY_EVENT_MAP:
                if active_type is not None:
                    annotations.append(
                        {
                            "event_id": len(annotations) + 1,
                            "event_type": active_type,
                            "start_sec": round(active_start, 2),
                            "end_sec": round(elapsed, 2),
                            "notes": f"{args.lighting}/{args.glasses}",
                        }
                    )
                active_type = KEY_EVENT_MAP[key]
                active_start = elapsed
            elif key == ord("0") and active_type is not None:
                annotations.append(
                    {
                        "event_id": len(annotations) + 1,
                        "event_type": active_type,
                        "start_sec": round(active_start, 2),
                        "end_sec": round(elapsed, 2),
                        "notes": f"{args.lighting}/{args.glasses}",
                    }
                )
                active_type = None
    finally:
        cap.release()
        writer.release()
        cv2.destroyAllWindows()

    with out_ann.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["event_id", "event_type", "start_sec", "end_sec", "notes"])
        w.writeheader()
        w.writerows(annotations)

    print(f"RECORD_DONE | video={out_video} | annotations={out_ann} | tags={len(annotations)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
