"""Unit tests for YAML configuration loading and validation."""

from pathlib import Path
import pytest

from dms.config import DMSConfig, load_config, validate_config


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_load_dev_pc_config() -> None:
    cfg = load_config(REPO_ROOT / "configs" / "dev_pc.yaml")
    assert cfg.profile == "dev_pc"
    assert cfg.capture.backend == "opencv"
    assert cfg.logging.record_raw_video is False
    assert cfg.events.mode == "proposed_adaptive"


def test_load_default_rpi5_config() -> None:
    cfg = load_config(REPO_ROOT / "configs" / "default_rpi5.yaml")
    assert cfg.profile == "default_rpi5"
    assert cfg.capture.backend == "picamera2"
    assert cfg.preprocess.enable_clahe is True
    assert cfg.visualization.show_window is False
    assert cfg.alerts.backend == "aplay"


def test_invalid_hysteresis_raises() -> None:
    cfg = DMSConfig()
    cfg.thresholds_fallback.ear_exit = cfg.thresholds_fallback.ear_enter
    with pytest.raises(ValueError, match="ear_exit"):
        validate_config(cfg)


def test_invalid_event_mode_raises() -> None:
    cfg = DMSConfig()
    cfg.events.mode = "nonexistent_mode"
    with pytest.raises(ValueError, match="Invalid events.mode"):
        validate_config(cfg)
