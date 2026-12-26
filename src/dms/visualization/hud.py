"""Minimal-overhead OpenCV HUD overlay (disabled by default on headless RPi 5 benchmarks)."""

from __future__ import annotations

from typing import List, Optional

import cv2
import numpy as np

from dms.types import CalibrationProfile, FaceObservation, GeometryMetrics


def draw_hud(
    frame_bgr: np.ndarray,
    observation: FaceObservation,
    metrics: GeometryMetrics,
    profile: Optional[CalibrationProfile],
    state_label: str,
    active_alerts: List[str],
    fps: float,
    draw_landmarks: bool = False,
) -> np.ndarray:
    canvas = frame_bgr.copy()
    h, w = canvas.shape[:2]

    if observation.detected and observation.bbox_xyxy is not None:
        x1, y1, x2, y2 = observation.bbox_xyxy
        box_color = (0, 0, 255) if active_alerts else (0, 210, 80)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), box_color, 2)
        if draw_landmarks and observation.landmarks_px is not None:
            for pt in observation.landmarks_px[::4]:
                cv2.circle(canvas, (int(pt[0]), int(pt[1])), 1, (80, 255, 80), -1)

    # Top translucent status banner
    overlay = canvas.copy()
    cv2.rectangle(overlay, (0, 0), (w, 96), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.65, canvas, 0.35, 0, canvas)

    status_color = (0, 255, 255) if state_label == "CALIBRATING" else ((0, 60, 255) if active_alerts else (80, 255, 120))
    cv2.putText(
        canvas,
        f"STATE: {state_label} | FPS: {fps:4.1f} | CAL: {profile.mode if profile else 'pending'}",
        (10, 24),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.58,
        status_color,
        2,
    )

    ear_th = f"{profile.ear_enter:.2f}" if profile else "--"
    mar_th = f"{profile.mar_enter:.2f}" if profile else "--"
    cv2.putText(
        canvas,
        f"EAR: {metrics.ear_fused:.3f} (th:{ear_th}) | MAR: {metrics.mar_smoothed:.3f} (th:{mar_th}) | PERCLOS: {metrics.perclos*100:4.1f}%",
        (10, 52),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.50,
        (235, 235, 235),
        1,
    )

    yaw_b = profile.yaw_baseline_deg if profile else 0.0
    pitch_b = profile.pitch_baseline_deg if profile else 0.0
    cv2.putText(
        canvas,
        f"Head dYaw: {metrics.yaw_deg - yaw_b:+5.1f} deg | dPitch: {metrics.pitch_deg - pitch_b:+5.1f} deg | Roll: {metrics.roll_deg:+5.1f} deg",
        (10, 78),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.50,
        (210, 230, 255),
        1,
    )

    if active_alerts:
        cv2.rectangle(canvas, (0, h - 42), (w, h), (0, 0, 200), -1)
        cv2.putText(
            canvas,
            "ALERT: " + " | ".join(active_alerts),
            (12, h - 14),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.70,
            (255, 255, 255),
            2,
        )

    return canvas
