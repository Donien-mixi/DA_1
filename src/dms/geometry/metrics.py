"""Facial geometry metrics: EAR, Pose-Aware Eye Fusion, MAR, and 6-point solvePnP Head Pose."""

from __future__ import annotations

import math
from typing import Sequence, Tuple

import cv2
import numpy as np

from dms.config import GeometryConfig
from dms.geometry.filters import OneEuroFilter, TimeWeightedPerclos
from dms.types import FaceObservation, GeometryMetrics, HeadPose

# Standard MediaPipe 468/478 landmark indices
# Note: RIGHT_EYE is on the left side of the unflipped image; LEFT_EYE on the right side.
RIGHT_EYE_INDICES: Tuple[int, int, int, int, int, int] = (33, 160, 158, 133, 153, 144)
LEFT_EYE_INDICES: Tuple[int, int, int, int, int, int] = (362, 385, 387, 263, 373, 380)

# Inner-mouth MAR landmarks (3 vertical pairs + horizontal inner lip corners)
MAR_HORIZONTAL_INDICES: Tuple[int, int] = (78, 308)
MAR_VERTICAL_PAIRS: Tuple[Tuple[int, int], ...] = ((81, 178), (13, 14), (311, 402))

# 6-point canonical anchors for cv2.solvePnP: nose tip, chin, right-eye outer, left-eye outer, mouth corners
PNP_6_INDICES: Tuple[int, int, int, int, int, int] = (1, 152, 33, 263, 61, 291)

# Canonical 3D generic head model (in mm, OpenCV camera-facing frame: +X right, +Y down, +Z into face)
CANONICAL_3D_FACE_MODEL = np.array(
    [
        (0.0, 0.0, 0.0),          # Nose tip (1)
        (0.0, 63.6, -12.5),       # Chin (152)
        (-43.3, -32.7, -26.0),    # Image-left eye outer corner (33)
        (43.3, -32.7, -26.0),     # Image-right eye outer corner (263)
        (-28.9, 28.9, -24.1),     # Image-left mouth corner (61)
        (28.9, 28.9, -24.1),      # Image-right mouth corner (291)
    ],
    dtype=np.float64,
)


def compute_ear(eye_pts_6: np.ndarray) -> float:
    """Compute Eye Aspect Ratio (Soukupova & Cech, CVWW 2016) from 6 ordered 2D eye landmarks."""
    pts = np.asarray(eye_pts_6, dtype=np.float64)
    if pts.shape[0] != 6:
        raise ValueError(f"Expected 6 eye points, got {pts.shape[0]}")
    horiz = float(np.linalg.norm(pts[0] - pts[3]))
    if horiz <= 1e-6:
        return 0.0
    v1 = float(np.linalg.norm(pts[1] - pts[5]))
    v2 = float(np.linalg.norm(pts[2] - pts[4]))
    ear = (v1 + v2) / (2.0 * horiz)
    return float(max(0.0, ear))


def fuse_pose_aware_ear(
    ear_image_left: float,
    ear_image_right: float,
    yaw_delta_deg: float,
    compensation_start_deg: float = 12.0,
    suppress_deg: float = 26.0,
) -> Tuple[float, bool]:
    """Fuse left/right EAR with perspective foreshortening compensation during mirror checks.

    When head turns by |yaw_delta_deg| > compensation_start_deg:
      - The eye turning away from the camera suffers 2D foreshortening (artificially lower EAR).
      - We smoothly shift fusion weight toward the more visible/near eye up to suppress_deg.
      - Above suppress_deg, eye closure checks are suspended (head distraction FSM owns the event).
    """
    abs_yaw = abs(float(yaw_delta_deg))
    if abs_yaw >= suppress_deg:
        return float(max(ear_image_left, ear_image_right)), False

    if abs_yaw <= compensation_start_deg:
        return float(0.5 * (ear_image_left + ear_image_right)), True

    # Smoothly shift weight [0.5 -> 0.85] toward the better-observed (larger) eye
    span = max(1e-3, suppress_deg - compensation_start_deg)
    alpha = (abs_yaw - compensation_start_deg) / span
    w_near = 0.5 + 0.35 * min(1.0, max(0.0, alpha))
    near_ear = max(ear_image_left, ear_image_right)
    far_ear = min(ear_image_left, ear_image_right)
    fused = w_near * near_ear + (1.0 - w_near) * far_ear
    return float(fused), True


def compute_mar(
    landmarks_px: np.ndarray,
    horiz_indices: Sequence[int] = MAR_HORIZONTAL_INDICES,
    vertical_pairs: Sequence[Tuple[int, int]] = MAR_VERTICAL_PAIRS,
) -> float:
    """Compute Mouth Aspect Ratio (MAR) from inner mouth landmarks (standardized for yawning)."""
    pts = np.asarray(landmarks_px, dtype=np.float64)
    horiz = float(np.linalg.norm(pts[horiz_indices[0], :2] - pts[horiz_indices[1], :2]))
    if horiz <= 1e-6:
        return 0.0
    vert_sum = 0.0
    for top_idx, bot_idx in vertical_pairs:
        vert_sum += float(np.linalg.norm(pts[top_idx, :2] - pts[bot_idx, :2]))
    mar = vert_sum / (len(vertical_pairs) * horiz)
    return float(max(0.0, mar))


def _rotation_matrix_to_euler_deg(rmat: np.ndarray) -> Tuple[float, float, float]:
    """Convert 3x3 rotation matrix to (pitch_deg, yaw_deg, roll_deg) using standard Tait-Bryan XYZ."""
    sy = math.sqrt(rmat[0, 0] * rmat[0, 0] + rmat[1, 0] * rmat[1, 0])
    singular = sy < 1e-6
    if not singular:
        pitch = math.atan2(rmat[2, 1], rmat[2, 2])
        yaw = math.atan2(-rmat[2, 0], sy)
        roll = math.atan2(rmat[1, 0], rmat[0, 0])
    else:
        pitch = math.atan2(-rmat[1, 2], rmat[1, 1])
        yaw = math.atan2(-rmat[2, 0], sy)
        roll = 0.0
    return math.degrees(pitch), math.degrees(yaw), math.degrees(roll)


def estimate_head_pose(landmarks_px: np.ndarray, image_w: int, image_h: int) -> HeadPose:
    """Estimate head orientation (Pitch, Yaw, Roll in degrees) via 6-point cv2.solvePnP.

    Conventions (driver facing camera):
      - pitch_deg < 0: nodding / looking down (e.g., phone or drowsiness nod)
      - pitch_deg > 0: tilting head up
      - yaw_deg   > 0 / < 0: turning head left/right
      - roll_deg: tilting head sideways
    """
    pts = np.asarray(landmarks_px, dtype=np.float64)
    if pts.shape[0] <= max(PNP_6_INDICES):
        return HeadPose(valid=False)

    image_points = np.array([pts[idx, :2] for idx in PNP_6_INDICES], dtype=np.float64)
    focal_length = float(max(image_w, image_h))
    camera_matrix = np.array(
        [
            [focal_length, 0.0, image_w / 2.0],
            [0.0, focal_length, image_h / 2.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    dist_coeffs = np.zeros((4, 1), dtype=np.float64)

    success, rvec, tvec = cv2.solvePnP(
        CANONICAL_3D_FACE_MODEL,
        image_points,
        camera_matrix,
        dist_coeffs,
        flags=cv2.SOLVEPNP_ITERATIVE,
    )
    if not success:
        return HeadPose(valid=False)

    rmat, _ = cv2.Rodrigues(rvec)
    pitch_deg, yaw_deg, roll_deg = _rotation_matrix_to_euler_deg(rmat)

    # Guard against 180-deg flip solutions from degenerate 2D points
    if abs(pitch_deg) > 90.0:
        pitch_deg = pitch_deg - math.copysign(180.0, pitch_deg)
    if abs(yaw_deg) > 90.0:
        yaw_deg = yaw_deg - math.copysign(180.0, yaw_deg)
    if abs(roll_deg) > 90.0:
        roll_deg = roll_deg - math.copysign(180.0, roll_deg)

    if any(math.isnan(v) or math.isinf(v) for v in (pitch_deg, yaw_deg, roll_deg)):
        return HeadPose(valid=False)

    return HeadPose(
        pitch_deg=float(pitch_deg),
        yaw_deg=float(yaw_deg),
        roll_deg=float(roll_deg),
        valid=True,
    )


class GeometryExtractor:
    """Stateful extractor combining One-Euro Filters, Pose-Aware EAR, MAR, Head Pose & PERCLOS."""

    def __init__(self, cfg: GeometryConfig, pose_compensation_enabled: bool = True) -> None:
        self.cfg = cfg
        self.pose_compensation_enabled = pose_compensation_enabled
        self._ear_filter = OneEuroFilter(cfg.one_euro_min_cutoff, cfg.one_euro_beta, cfg.one_euro_d_cutoff)
        self._mar_filter = OneEuroFilter(cfg.one_euro_min_cutoff, cfg.one_euro_beta, cfg.one_euro_d_cutoff)
        self._pitch_filter = OneEuroFilter(cfg.one_euro_min_cutoff, cfg.one_euro_beta, cfg.one_euro_d_cutoff)
        self._yaw_filter = OneEuroFilter(cfg.one_euro_min_cutoff, cfg.one_euro_beta, cfg.one_euro_d_cutoff)
        self._roll_filter = OneEuroFilter(cfg.one_euro_min_cutoff, cfg.one_euro_beta, cfg.one_euro_d_cutoff)
        self.perclos_tracker = TimeWeightedPerclos(window_sec=cfg.perclos_window_sec)

    def reset(self) -> None:
        self._ear_filter.reset()
        self._mar_filter.reset()
        self._pitch_filter.reset()
        self._yaw_filter.reset()
        self._roll_filter.reset()
        self.perclos_tracker.reset()

    def extract(
        self,
        observation: FaceObservation,
        timestamp_monotonic: float,
        image_w: int,
        image_h: int,
        yaw_baseline_deg: float = 0.0,
        ear_closed_threshold: float = 0.21,
    ) -> GeometryMetrics:
        if not observation.detected or observation.landmarks_px is None:
            perclos = self.perclos_tracker.update(timestamp_monotonic, is_closed=False, valid=False)
            return GeometryMetrics(
                timestamp_monotonic=timestamp_monotonic,
                face_detected=False,
                perclos=perclos,
            )

        lm = observation.landmarks_px
        ear_right = compute_ear(lm[list(RIGHT_EYE_INDICES), :2])
        ear_left = compute_ear(lm[list(LEFT_EYE_INDICES), :2])
        ear_raw = 0.5 * (ear_left + ear_right)

        mar_raw = compute_mar(lm)
        pose = estimate_head_pose(lm, image_w, image_h)

        if pose.valid:
            pitch_s = self._pitch_filter.update(pose.pitch_deg, timestamp_monotonic)
            yaw_s = self._yaw_filter.update(pose.yaw_deg, timestamp_monotonic)
            roll_s = self._roll_filter.update(pose.roll_deg, timestamp_monotonic)
        else:
            pitch_s, yaw_s, roll_s = 0.0, 0.0, 0.0

        if self.pose_compensation_enabled and pose.valid:
            ear_pose_fused, eye_valid = fuse_pose_aware_ear(
                ear_image_left=ear_right,
                ear_image_right=ear_left,
                yaw_delta_deg=yaw_s - yaw_baseline_deg,
                compensation_start_deg=self.cfg.pose_yaw_compensation_start_deg,
                suppress_deg=self.cfg.pose_yaw_eye_suppress_deg,
            )
        else:
            ear_pose_fused, eye_valid = ear_raw, True

        ear_smoothed = self._ear_filter.update(ear_pose_fused, timestamp_monotonic)
        mar_smoothed = self._mar_filter.update(mar_raw, timestamp_monotonic)

        is_eye_closed = eye_valid and (ear_smoothed < ear_closed_threshold)
        perclos = self.perclos_tracker.update(timestamp_monotonic, is_closed=is_eye_closed, valid=eye_valid)

        return GeometryMetrics(
            timestamp_monotonic=timestamp_monotonic,
            face_detected=True,
            ear_left=ear_left,
            ear_right=ear_right,
            ear_raw=ear_raw,
            ear_fused=ear_smoothed,
            eye_metrics_valid=eye_valid,
            perclos=perclos,
            mar_raw=mar_raw,
            mar_smoothed=mar_smoothed,
            pitch_deg=pitch_s,
            yaw_deg=yaw_s,
            roll_deg=roll_s,
            pose_valid=pose.valid,
        )
