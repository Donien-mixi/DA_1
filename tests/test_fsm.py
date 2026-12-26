"""Unit tests for Monotonic Event FSM (FPS invariance, blink immunity, talking guard, grace period, JSONL)."""

import json
import math
from pathlib import Path

import pytest

from dms.config import EventsConfig
from dms.events import DMSEventFSM
from dms.logging import OfflineEventLogger
from dms.types import CalibrationProfile, GeometryMetrics


def _profile(mode: str = "auto") -> CalibrationProfile:
    return CalibrationProfile(
        mode=mode,
        ear_baseline=0.30,
        ear_mad=0.01,
        mar_baseline=0.15,
        yaw_baseline_deg=0.0,
        pitch_baseline_deg=0.0,
        ear_enter=0.22,
        ear_exit=0.245,
        mar_enter=0.50,
        mar_exit=0.42,
        yaw_delta_deg=28.0,
        yaw_exit_deg=22.0,
        pitch_down_deg=-18.0,
        pitch_down_exit_deg=-13.0,
        pitch_up_deg=22.0,
        pitch_up_exit_deg=17.0,
        sample_count=100,
    )


def _m(
    ts: float,
    ear: float = 0.30,
    mar: float = 0.15,
    yaw: float = 0.0,
    pitch: float = 0.0,
    detected: bool = True,
    eye_valid: bool = True,
    perclos: float = 0.0,
) -> GeometryMetrics:
    return GeometryMetrics(
        timestamp_monotonic=ts,
        face_detected=detected,
        ear_left=ear,
        ear_right=ear,
        ear_raw=ear,
        ear_fused=ear,
        eye_metrics_valid=eye_valid,
        perclos=perclos,
        mar_raw=mar,
        mar_smoothed=mar,
        pitch_deg=pitch,
        yaw_deg=yaw,
        roll_deg=0.0,
        pose_valid=detected,
    )


def test_natural_blink_does_not_alert() -> None:
    fsm = DMSEventFSM(EventsConfig(drowsy_eye_duration_sec=1.5))
    prof = _profile()
    events = []
    for i in range(60):  # 2.0s at 30 FPS; blink during [0.5, 0.8s] (0.3s)
        t = i / 30.0
        ear = 0.12 if (0.5 <= t <= 0.8) else 0.30
        events.extend(fsm.update(_m(t, ear=ear), prof))
    assert events == []


@pytest.mark.parametrize("fps", [10.0, 15.0, 30.0])
def test_proposed_fsm_is_fps_invariant(fps: float) -> None:
    """Prolonged 1.7s eye closure triggers at ~1.5s regardless of 10, 15, or 30 FPS."""
    fsm = DMSEventFSM(EventsConfig(mode="proposed_adaptive", drowsy_eye_duration_sec=1.5))
    prof = _profile()
    trigger_time = None
    total_frames = int(3.0 * fps)
    for i in range(total_frames):
        t = i / fps
        ear = 0.13 if (0.5 <= t <= 2.3) else 0.30
        evs = fsm.update(_m(t, ear=ear), prof)
        if evs and evs[0].event_type == "DROWSY_EYE":
            trigger_time = t - 0.5
            break
    assert trigger_time is not None
    assert 1.48 <= trigger_time <= 1.65


def test_baseline_frame_count_fails_at_low_fps() -> None:
    """Demonstrates why legacy frame counting fails when RPi 5 FPS drops to 10 FPS."""
    fsm = DMSEventFSM(EventsConfig(mode="baseline_frame_count", drowsy_eye_duration_sec=1.5, baseline_assumed_fps=30.0))
    prof = _profile(mode="fixed")
    events = []
    # Eye closed for 2.0s at 10 FPS (only 20 frames < 45 expected frames -> MISSED!)
    for i in range(30):
        t = i / 10.0
        ear = 0.13 if (0.5 <= t <= 2.5) else 0.30
        events.extend(fsm.update(_m(t, ear=ear), prof))
    assert events == []


def test_talking_oscillation_rejected_while_genuine_yawn_detected() -> None:
    prof = _profile()

    # 1) Rapid talking oscillations across 3.0s (MAR swings 0.25 <-> 0.62 at ~2.5 Hz)
    fsm_talk = DMSEventFSM(EventsConfig(mode="proposed_adaptive", yawn_duration_sec=2.0))
    talk_events = []
    for i in range(90):
        t = i / 30.0
        mar = 0.435 + 0.19 * math.sin(2.0 * math.pi * 2.5 * t)
        talk_events.extend(fsm_talk.update(_m(t, mar=mar), prof))
    assert [e for e in talk_events if e.event_type == "YAWN"] == []

    # 2) Smooth sustained wide genuine yawn (bell curve MAR 0.45 -> 0.90 -> 0.45 over 2.4s)
    fsm_yawn = DMSEventFSM(EventsConfig(mode="proposed_adaptive", yawn_duration_sec=1.7, yawn_max_oscillation_std=0.085))
    yawn_events = []
    for i in range(90):
        t = i / 30.0
        if 0.3 <= t <= 2.7:
            prog = (t - 0.3) / 2.4
            mar = 0.46 + 0.44 * math.sin(math.pi * prog)
        else:
            mar = 0.01
        yawn_events.extend(fsm_yawn.update(_m(t, mar=mar), prof))
    assert any(e.event_type == "YAWN" for e in yawn_events)


def test_short_mirror_glance_ignored_long_distraction_detected() -> None:
    fsm = DMSEventFSM(EventsConfig(mode="proposed_adaptive", distraction_duration_sec=2.2))
    prof = _profile()
    events = []
    # 0.5..1.7s: 1.2s mirror glance -> MUST NOT ALERT
    # 3.0..5.6s: 2.6s sustained look away -> MUST ALERT
    for i in range(200):
        t = i / 30.0
        if 0.5 <= t <= 1.7:
            yaw = 32.0
        elif 3.0 <= t <= 5.6:
            yaw = 33.0
        else:
            yaw = 1.0
        events.extend(fsm.update(_m(t, yaw=yaw, eye_valid=(abs(yaw) < 26.0)), prof))

    dist_events = [e for e in events if e.event_type == "DISTRACTION_HEAD"]
    assert len(dist_events) == 1
    assert dist_events[0].monotonic_sec >= 5.1


def test_face_lost_grace_and_occlusion_alert_and_jsonl_schema(tmp_path: Path) -> None:
    fsm = DMSEventFSM(EventsConfig(face_lost_grace_sec=0.5, face_lost_alert_sec=3.0), session_id="test_sess")
    prof = _profile()
    events = []
    for i in range(120):  # 4.0s face completely lost
        events.extend(fsm.update(_m(i / 30.0, detected=False), prof))

    assert any(e.event_type == "FACE_OCCLUDED_OR_LOST" for e in events)
    assert not any(e.event_type == "DROWSY_EYE" for e in events)

    with OfflineEventLogger(tmp_path, session_id="test_sess", enabled=True) as logger:
        logger.log_event(events[0])
        log_file = logger.log_path

    assert log_file is not None and log_file.exists()
    line = json.loads(log_file.read_text(encoding="utf-8").strip())
    assert line["schema_version"] == "1.0"
    assert line["adas_context"] is None
    assert line["event_type"] == "FACE_OCCLUDED_OR_LOST"
    assert line["calibration_mode"] == "auto"
