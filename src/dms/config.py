"""YAML configuration loader and validator for DA_1 DMS."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

import yaml


@dataclass
class CaptureConfig:
    backend: str = "opencv"
    device_id: int = 0
    video_path: Optional[str] = None
    width: int = 640
    height: int = 480
    target_fps: int = 30
    threaded: bool = True
    flip_horizontal: bool = False


@dataclass
class PreprocessConfig:
    inference_width: int = 480
    enable_clahe: bool = False
    clahe_clip_limit: float = 2.0
    clahe_tile_grid_size: int = 8


@dataclass
class PerceptionConfig:
    backend: str = "mediapipe"
    model_path: str = "models/face_landmarker.task"
    min_face_detection_confidence: float = 0.5
    min_face_presence_confidence: float = 0.5
    min_tracking_confidence: float = 0.5
    num_faces: int = 1


@dataclass
class GeometryConfig:
    one_euro_min_cutoff: float = 1.2
    one_euro_beta: float = 0.08
    one_euro_d_cutoff: float = 1.0
    pose_yaw_compensation_start_deg: float = 12.0
    pose_yaw_eye_suppress_deg: float = 26.0
    perclos_window_sec: float = 60.0


@dataclass
class CalibrationConfig:
    enabled: bool = True
    duration_sec: float = 8.0
    timeout_sec: float = 15.0
    min_valid_samples: int = 40
    max_calib_yaw_deg: float = 18.0
    max_calib_pitch_deg: float = 18.0
    ear_trim_low_ratio: float = 0.15
    k_ear_enter: float = 0.74
    ear_hysteresis_margin: float = 0.025
    min_ear_thresh: float = 0.14
    max_ear_thresh: float = 0.27
    delta_mar_enter: float = 0.24
    mar_hysteresis_margin: float = 0.05
    min_mar_thresh: float = 0.42
    max_mar_thresh: float = 0.75


@dataclass
class FallbackThresholdsConfig:
    ear_enter: float = 0.21
    ear_exit: float = 0.235
    mar_enter: float = 0.52
    mar_exit: float = 0.45
    yaw_delta_deg: float = 28.0
    yaw_exit_deg: float = 22.0
    pitch_down_deg: float = -18.0
    pitch_down_exit_deg: float = -13.0
    pitch_up_deg: float = 22.0
    pitch_up_exit_deg: float = 17.0


@dataclass
class EventsConfig:
    mode: str = "proposed_adaptive"
    drowsy_eye_duration_sec: float = 1.5
    yawn_duration_sec: float = 2.0
    yawn_min_continuity_ratio: float = 0.85
    yawn_max_oscillation_std: float = 0.14
    distraction_duration_sec: float = 2.2
    perclos_alert_threshold: float = 0.30
    perclos_min_elapsed_sec: float = 30.0
    face_lost_grace_sec: float = 0.5
    face_lost_alert_sec: float = 3.0
    cooldown_sec: float = 3.0
    baseline_assumed_fps: float = 30.0


@dataclass
class AlertsConfig:
    backend: str = "mock"
    cooldown_sec: float = 3.0
    audio_dir: str = "assets/audio"


@dataclass
class LoggingConfig:
    output_dir: str = "logs"
    enable_jsonl: bool = True
    record_raw_video: bool = False


@dataclass
class VisualizationConfig:
    show_window: bool = False
    window_name: str = "DA_1 DMS"
    draw_landmarks: bool = False


@dataclass
class DMSConfig:
    profile: str = "dev_pc"
    capture: CaptureConfig = field(default_factory=CaptureConfig)
    preprocess: PreprocessConfig = field(default_factory=PreprocessConfig)
    perception: PerceptionConfig = field(default_factory=PerceptionConfig)
    geometry: GeometryConfig = field(default_factory=GeometryConfig)
    calibration: CalibrationConfig = field(default_factory=CalibrationConfig)
    thresholds_fallback: FallbackThresholdsConfig = field(default_factory=FallbackThresholdsConfig)
    events: EventsConfig = field(default_factory=EventsConfig)
    alerts: AlertsConfig = field(default_factory=AlertsConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    visualization: VisualizationConfig = field(default_factory=VisualizationConfig)


def _merge_dataclass(cls: type, data: Optional[Dict[str, Any]]) -> Any:
    if not data:
        return cls()
    valid_keys = {f.name for f in cls.__dataclass_fields__.values()}
    unknown = set(data.keys()) - valid_keys
    if unknown:
        raise ValueError(f"Unknown config keys for {cls.__name__}: {sorted(unknown)}")
    return cls(**data)


def validate_config(cfg: DMSConfig) -> DMSConfig:
    if cfg.thresholds_fallback.ear_exit <= cfg.thresholds_fallback.ear_enter:
        raise ValueError("thresholds_fallback.ear_exit must be > ear_enter for hysteresis")
    if cfg.thresholds_fallback.mar_exit >= cfg.thresholds_fallback.mar_enter:
        raise ValueError("thresholds_fallback.mar_exit must be < mar_enter for hysteresis")
    if cfg.events.mode not in {"baseline_frame_count", "fixed_monotonic", "proposed_adaptive"}:
        raise ValueError(f"Invalid events.mode: {cfg.events.mode}")
    if cfg.calibration.duration_sec <= 0 or cfg.calibration.timeout_sec < cfg.calibration.duration_sec:
        raise ValueError("calibration.timeout_sec must be >= calibration.duration_sec > 0")
    if cfg.events.drowsy_eye_duration_sec <= 0 or cfg.events.yawn_duration_sec <= 0:
        raise ValueError("Event durations must be positive")
    return cfg


def load_config(path: str | Path) -> DMSConfig:
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise FileNotFoundError(f"Config file not found: {cfg_path}")
    with cfg_path.open("r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    if not isinstance(raw, dict):
        raise ValueError(f"Config file must be a YAML mapping: {cfg_path}")

    cfg = DMSConfig(
        profile=str(raw.get("profile", "custom")),
        capture=_merge_dataclass(CaptureConfig, raw.get("capture")),
        preprocess=_merge_dataclass(PreprocessConfig, raw.get("preprocess")),
        perception=_merge_dataclass(PerceptionConfig, raw.get("perception")),
        geometry=_merge_dataclass(GeometryConfig, raw.get("geometry")),
        calibration=_merge_dataclass(CalibrationConfig, raw.get("calibration")),
        thresholds_fallback=_merge_dataclass(FallbackThresholdsConfig, raw.get("thresholds_fallback")),
        events=_merge_dataclass(EventsConfig, raw.get("events")),
        alerts=_merge_dataclass(AlertsConfig, raw.get("alerts")),
        logging=_merge_dataclass(LoggingConfig, raw.get("logging")),
        visualization=_merge_dataclass(VisualizationConfig, raw.get("visualization")),
    )
    return validate_config(cfg)
