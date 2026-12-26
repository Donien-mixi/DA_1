"""Unit tests for Per-Subject Auto-Calibration (blink immunity, personalization, fallback)."""

from dms.calibration import SubjectCalibrator
from dms.config import CalibrationConfig, FallbackThresholdsConfig
from dms.types import GeometryMetrics


def _make_metric(ts: float, ear: float = 0.30, mar: float = 0.16, yaw: float = 2.0, pitch: float = -1.0, detected: bool = True) -> GeometryMetrics:
    return GeometryMetrics(
        timestamp_monotonic=ts,
        face_detected=detected,
        ear_left=ear,
        ear_right=ear,
        ear_raw=ear,
        ear_fused=ear,
        eye_metrics_valid=detected,
        mar_raw=mar,
        mar_smoothed=mar,
        pitch_deg=pitch,
        yaw_deg=yaw,
        roll_deg=0.0,
        pose_valid=detected,
    )


def test_auto_calibration_ignores_natural_blinks_and_personalizes() -> None:
    cal_cfg = CalibrationConfig(duration_sec=5.0, timeout_sec=10.0, min_valid_samples=30, ear_trim_low_ratio=0.15)
    fb_cfg = FallbackThresholdsConfig()

    # Subject A: narrow eyes / glasses (baseline EAR ~ 0.24) + 12% blinks at 0.05
    cal_a = SubjectCalibrator(cal_cfg, fb_cfg)
    for i in range(160):
        t = i / 30.0
        ear = 0.05 if (i % 10 == 0) else 0.24
        prof_a = cal_a.update(_make_metric(t, ear=ear, yaw=4.0, pitch=-3.0))
        if prof_a is not None:
            break

    # Subject B: wide eyes (baseline EAR ~ 0.34)
    cal_b = SubjectCalibrator(cal_cfg, fb_cfg)
    for i in range(160):
        t = i / 30.0
        prof_b = cal_b.update(_make_metric(t, ear=0.34, yaw=-2.0, pitch=1.0))
        if prof_b is not None:
            break

    assert prof_a is not None and prof_a.mode == "auto"
    assert prof_b is not None and prof_b.mode == "auto"
    assert abs(prof_a.ear_baseline - 0.24) < 0.01  # Blink-immune!
    assert abs(prof_a.yaw_baseline_deg - 4.0) < 0.5
    assert prof_a.ear_enter < prof_b.ear_enter  # Personalized thresholds!
    assert prof_a.ear_exit > prof_a.ear_enter
    assert prof_a.mar_exit < prof_a.mar_enter


def test_auto_calibration_fallback_on_sunglasses_timeout() -> None:
    cal_cfg = CalibrationConfig(duration_sec=5.0, timeout_sec=8.0, min_valid_samples=40)
    fb_cfg = FallbackThresholdsConfig(ear_enter=0.21, ear_exit=0.235)
    cal = SubjectCalibrator(cal_cfg, fb_cfg)

    prof = None
    for i in range(260):
        prof = cal.update(_make_metric(i / 30.0, detected=False))
        if prof is not None:
            break

    assert prof is not None
    assert prof.mode == "fallback"
    assert prof.ear_enter == fb_cfg.ear_enter


def test_fixed_mode_when_calibration_disabled() -> None:
    cal = SubjectCalibrator(CalibrationConfig(enabled=False), FallbackThresholdsConfig())
    assert cal.is_ready is True
    assert cal.profile is not None
    assert cal.profile.mode == "fixed"


def test_off_axis_dashboard_camera_calibration_learns_mount_angle() -> None:
    """Regression test (from real DMD gA_1): off-center car camera at +24 deg yaw must calibrate cleanly."""
    cal_cfg = CalibrationConfig(
        duration_sec=5.0,
        timeout_sec=10.0,
        min_valid_samples=30,
        max_calib_yaw_deg=38.0,
        max_calib_pitch_deg=32.0,
    )
    cal = SubjectCalibrator(cal_cfg, FallbackThresholdsConfig())
    prof = None
    for i in range(160):
        prof = cal.update(_make_metric(i / 30.0, ear=0.28, mar=0.01, yaw=24.5, pitch=14.0))
        if prof is not None:
            break
    assert prof is not None
    assert prof.mode == "auto"
    assert abs(prof.yaw_baseline_deg - 24.5) < 0.5
    assert abs(prof.pitch_baseline_deg - 14.0) < 0.5

