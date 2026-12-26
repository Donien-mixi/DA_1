"""Core typed data contracts shared across all DA_1 DMS modules."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Optional, Tuple

import numpy as np


@dataclass
class FramePacket:
    frame_bgr: np.ndarray
    timestamp_monotonic: float
    frame_index: int
    width: int
    height: int
    source_fps: float = 30.0


@dataclass
class FaceObservation:
    detected: bool
    landmarks_px: Optional[np.ndarray] = None     # Shape (N, 2) or (N, 3) in original frame pixel coords
    landmarks_norm: Optional[np.ndarray] = None   # Shape (N, 3) normalized [0, 1]
    bbox_xyxy: Optional[Tuple[int, int, int, int]] = None
    inference_ms: float = 0.0


@dataclass
class HeadPose:
    pitch_deg: float = 0.0
    yaw_deg: float = 0.0
    roll_deg: float = 0.0
    valid: bool = False


@dataclass
class GeometryMetrics:
    timestamp_monotonic: float
    face_detected: bool
    ear_left: float = 0.0
    ear_right: float = 0.0
    ear_raw: float = 0.0
    ear_fused: float = 0.0
    eye_metrics_valid: bool = False
    perclos: float = 0.0
    mar_raw: float = 0.0
    mar_smoothed: float = 0.0
    pitch_deg: float = 0.0
    yaw_deg: float = 0.0
    roll_deg: float = 0.0
    pose_valid: bool = False


@dataclass
class CalibrationProfile:
    mode: str  # "auto" | "fallback" | "fixed"
    ear_baseline: float
    ear_mad: float
    mar_baseline: float
    yaw_baseline_deg: float
    pitch_baseline_deg: float
    ear_enter: float
    ear_exit: float
    mar_enter: float
    mar_exit: float
    yaw_delta_deg: float
    yaw_exit_deg: float
    pitch_down_deg: float
    pitch_down_exit_deg: float
    pitch_up_deg: float
    pitch_up_exit_deg: float
    sample_count: int = 0


@dataclass
class DMSEvent:
    session_id: str
    timestamp_iso: str
    monotonic_sec: float
    event_type: str
    severity: str
    duration_sec: float
    metrics: Dict[str, Any]
    calibration_mode: str
    schema_version: str = "1.0"
    adas_context: Optional[Dict[str, Any]] = field(default=None)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
