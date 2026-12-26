"""Blink-immune Per-Subject Auto-Calibration for Vietnamese drivers, glasses, and seating angles."""

from __future__ import annotations

from typing import List, Optional

import numpy as np

from dms.config import CalibrationConfig, FallbackThresholdsConfig
from dms.types import CalibrationProfile, GeometryMetrics


def _clamp(value: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, value)))


class SubjectCalibrator:
    """Collects neutral driving baseline over the first 5-10 monotonic seconds.

    Key properties:
      - Filters out head-turned frames during calibration (|yaw|, |pitch| bounds).
      - Trims lowest `ear_trim_low_ratio` (15%) EAR samples to discard natural blinks.
      - Uses Median + MAD instead of raw mean for robustness against outlier frames.
      - Gracefully enters `fallback` mode after `timeout_sec` if glasses/occlusion block eyes.
    """

    def __init__(
        self,
        cal_cfg: CalibrationConfig,
        fallback_cfg: FallbackThresholdsConfig,
    ) -> None:
        self.cal_cfg = cal_cfg
        self.fallback_cfg = fallback_cfg
        self._start_ts: Optional[float] = None
        self._ears: List[float] = []
        self._mars: List[float] = []
        self._yaws: List[float] = []
        self._pitches: List[float] = []
        self._profile: Optional[CalibrationProfile] = None

        if not self.cal_cfg.enabled:
            self._profile = self._build_fallback_profile(mode="fixed", sample_count=0)

    def reset(self) -> None:
        self._start_ts = None
        self._ears.clear()
        self._mars.clear()
        self._yaws.clear()
        self._pitches.clear()
        self._profile = None if self.cal_cfg.enabled else self._build_fallback_profile(mode="fixed", sample_count=0)

    @property
    def is_ready(self) -> bool:
        return self._profile is not None

    @property
    def profile(self) -> Optional[CalibrationProfile]:
        return self._profile

    def progress(self, current_ts: float) -> float:
        if self._profile is not None:
            return 1.0
        if self._start_ts is None:
            return 0.0
        return _clamp((current_ts - self._start_ts) / max(1e-3, self.cal_cfg.duration_sec), 0.0, 1.0)

    def _build_fallback_profile(self, mode: str, sample_count: int) -> CalibrationProfile:
        fb = self.fallback_cfg
        return CalibrationProfile(
            mode=mode,
            ear_baseline=round(fb.ear_enter / max(1e-3, self.cal_cfg.k_ear_enter), 4),
            ear_mad=0.0,
            mar_baseline=max(0.05, fb.mar_enter - self.cal_cfg.delta_mar_enter),
            yaw_baseline_deg=0.0,
            pitch_baseline_deg=0.0,
            ear_enter=fb.ear_enter,
            ear_exit=fb.ear_exit,
            mar_enter=fb.mar_enter,
            mar_exit=fb.mar_exit,
            yaw_delta_deg=fb.yaw_delta_deg,
            yaw_exit_deg=fb.yaw_exit_deg,
            pitch_down_deg=fb.pitch_down_deg,
            pitch_down_exit_deg=fb.pitch_down_exit_deg,
            pitch_up_deg=fb.pitch_up_deg,
            pitch_up_exit_deg=fb.pitch_up_exit_deg,
            sample_count=sample_count,
        )

    def update(self, metrics: GeometryMetrics) -> Optional[CalibrationProfile]:
        """Feed one GeometryMetrics frame; returns finalized CalibrationProfile once ready."""
        if self._profile is not None:
            return self._profile

        ts = metrics.timestamp_monotonic
        if self._start_ts is None:
            self._start_ts = ts

        if (
            metrics.face_detected
            and metrics.eye_metrics_valid
            and metrics.pose_valid
            and metrics.ear_raw > 0.08
            and abs(metrics.yaw_deg) <= self.cal_cfg.max_calib_yaw_deg
            and abs(metrics.pitch_deg) <= self.cal_cfg.max_calib_pitch_deg
        ):
            self._ears.append(float(metrics.ear_raw))
            self._mars.append(float(metrics.mar_raw))
            self._yaws.append(float(metrics.yaw_deg))
            self._pitches.append(float(metrics.pitch_deg))

        elapsed = ts - self._start_ts
        if elapsed >= self.cal_cfg.duration_sec and len(self._ears) >= self.cal_cfg.min_valid_samples:
            self._profile = self._finalize_auto_profile()
            return self._profile

        if elapsed >= self.cal_cfg.timeout_sec:
            self._profile = self._build_fallback_profile(mode="fallback", sample_count=len(self._ears))
            return self._profile

        return None

    def _finalize_auto_profile(self) -> CalibrationProfile:
        ears_sorted = np.sort(np.asarray(self._ears, dtype=np.float64))
        trim_count = int(len(ears_sorted) * self.cal_cfg.ear_trim_low_ratio)
        trimmed_ears = ears_sorted[trim_count:] if trim_count < len(ears_sorted) - 5 else ears_sorted

        ear_baseline = float(np.median(trimmed_ears))
        ear_mad = float(np.median(np.abs(trimmed_ears - ear_baseline)))
        mar_baseline = float(np.median(np.asarray(self._mars, dtype=np.float64)))
        yaw_baseline = float(np.median(np.asarray(self._yaws, dtype=np.float64)))
        pitch_baseline = float(np.median(np.asarray(self._pitches, dtype=np.float64)))

        ear_enter = _clamp(
            ear_baseline * self.cal_cfg.k_ear_enter,
            self.cal_cfg.min_ear_thresh,
            self.cal_cfg.max_ear_thresh,
        )
        ear_exit = min(ear_baseline * 0.92, ear_enter + self.cal_cfg.ear_hysteresis_margin)
        if ear_exit <= ear_enter:
            ear_exit = ear_enter + 0.015

        mar_enter = _clamp(
            mar_baseline + self.cal_cfg.delta_mar_enter,
            self.cal_cfg.min_mar_thresh,
            self.cal_cfg.max_mar_thresh,
        )
        mar_exit = max(mar_baseline + 0.08, mar_enter - self.cal_cfg.mar_hysteresis_margin)
        if mar_exit >= mar_enter:
            mar_exit = mar_enter - 0.03

        fb = self.fallback_cfg
        return CalibrationProfile(
            mode="auto",
            ear_baseline=round(ear_baseline, 4),
            ear_mad=round(ear_mad, 4),
            mar_baseline=round(mar_baseline, 4),
            yaw_baseline_deg=round(yaw_baseline, 2),
            pitch_baseline_deg=round(pitch_baseline, 2),
            ear_enter=round(ear_enter, 4),
            ear_exit=round(ear_exit, 4),
            mar_enter=round(mar_enter, 4),
            mar_exit=round(mar_exit, 4),
            yaw_delta_deg=fb.yaw_delta_deg,
            yaw_exit_deg=fb.yaw_exit_deg,
            pitch_down_deg=fb.pitch_down_deg,
            pitch_down_exit_deg=fb.pitch_down_exit_deg,
            pitch_up_deg=fb.pitch_up_deg,
            pitch_up_exit_deg=fb.pitch_up_exit_deg,
            sample_count=len(self._ears),
        )
