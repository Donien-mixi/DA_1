"""Per-subject auto-calibration (blink-immune Median/MAD estimator + safe fallback)."""

from .calibrator import SubjectCalibrator

__all__ = ["SubjectCalibrator"]
