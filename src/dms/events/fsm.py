"""Real-time Monotonic Event State Machine for DA_1 DMS.

All event durations strictly use monotonic seconds (`metrics.timestamp_monotonic`)
rather than wall-clock time or naive frame counts (except in the explicit
`baseline_frame_count` ablation mode used purely as the scientific negative control).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Deque, Dict, List, Optional, Tuple

import numpy as np

from dms.config import EventsConfig
from dms.types import CalibrationProfile, DMSEvent, GeometryMetrics


@dataclass
class _ConditionState:
    active: bool = False
    start_ts: Optional[float] = None
    frame_count: int = 0
    alert_fired_for_episode: bool = False


class DMSEventFSM:
    """Stateful event engine supporting 3 scientific evaluation modes:
      - `proposed_adaptive`: monotonic clock + hysteresis + talking-vs-yawn oscillation guard + face-lost grace
      - `fixed_monotonic`: monotonic clock without hysteresis/oscillation guard
      - `baseline_frame_count`: legacy frame-counting baseline (for Ablation Study)
    """

    def __init__(self, cfg: EventsConfig, session_id: str = "session_default") -> None:
        self.cfg = cfg
        self.session_id = session_id

        self._eye = _ConditionState()
        self._yawn = _ConditionState()
        self._distraction = _ConditionState()
        self._face_lost = _ConditionState()

        self._mar_episode_samples: Deque[float] = deque(maxlen=180)
        self._last_alert_ts: Dict[str, float] = {}
        self._start_session_ts: Optional[float] = None
        self._last_valid_face_ts: Optional[float] = None
        self.active_alerts: List[str] = []

    def reset(self) -> None:
        self._eye = _ConditionState()
        self._yawn = _ConditionState()
        self._distraction = _ConditionState()
        self._face_lost = _ConditionState()
        self._mar_episode_samples.clear()
        self._last_alert_ts.clear()
        self._start_session_ts = None
        self._last_valid_face_ts = None
        self.active_alerts.clear()

    def _can_emit(self, event_type: str, ts: float) -> bool:
        last_ts = self._last_alert_ts.get(event_type)
        if last_ts is None:
            return True
        return (ts - last_ts) >= self.cfg.cooldown_sec

    def _make_event(
        self,
        event_type: str,
        severity: str,
        duration_sec: float,
        metrics: GeometryMetrics,
        profile: CalibrationProfile,
    ) -> DMSEvent:
        self._last_alert_ts[event_type] = metrics.timestamp_monotonic
        return DMSEvent(
            schema_version="1.0",
            session_id=self.session_id,
            timestamp_iso=datetime.now(timezone.utc).astimezone().isoformat(timespec="milliseconds"),
            monotonic_sec=round(metrics.timestamp_monotonic, 3),
            event_type=event_type,
            severity=severity,
            duration_sec=round(duration_sec, 3),
            metrics={
                "ear": round(metrics.ear_fused, 4),
                "ear_baseline": round(profile.ear_baseline, 4),
                "mar": round(metrics.mar_smoothed, 4),
                "yaw_delta_deg": round(metrics.yaw_deg - profile.yaw_baseline_deg, 2),
                "pitch_delta_deg": round(metrics.pitch_deg - profile.pitch_baseline_deg, 2),
                "perclos_60s": round(metrics.perclos, 4),
            },
            calibration_mode=profile.mode,
            adas_context=None,
        )

    def _update_condition_hysteresis(
        self,
        state: _ConditionState,
        enter_cond: bool,
        stay_cond: bool,
        ts: float,
    ) -> Tuple[bool, float]:
        """Update binary condition using 2-threshold hysteresis; returns (is_active, elapsed_sec)."""
        if not state.active:
            if enter_cond:
                state.active = True
                state.start_ts = ts
                state.frame_count = 1
                state.alert_fired_for_episode = False
        else:
            if stay_cond:
                state.frame_count += 1
            else:
                state.active = False
                state.start_ts = None
                state.frame_count = 0
                state.alert_fired_for_episode = False

        if not state.active or state.start_ts is None:
            return False, 0.0
        return True, max(0.0, ts - state.start_ts)

    def _duration_reached(self, state: _ConditionState, elapsed_sec: float, target_sec: float) -> bool:
        if self.cfg.mode == "baseline_frame_count":
            needed_frames = max(1, int(round(target_sec * self.cfg.baseline_assumed_fps)))
            return state.frame_count >= needed_frames
        return elapsed_sec >= target_sec

    def _is_genuine_yawn(self, profile: CalibrationProfile) -> bool:
        """Distinguish sustained smooth yawn from oscillating speech/talking.

        A genuine wide yawn smoothly rises and falls (high raw std is normal!),
        but maintains high continuity above `mar_exit` with low frame-to-frame
        jitter (mean |dMAR|). Rapid speech produces choppy step-to-step oscillations.
        """
        if self.cfg.mode != "proposed_adaptive":
            return True
        if len(self._mar_episode_samples) < 5:
            return True
        arr = np.asarray(self._mar_episode_samples, dtype=np.float64)
        continuity = float(np.mean(arr >= profile.mar_exit))
        mean_abs_step = float(np.mean(np.abs(np.diff(arr))))
        return (
            continuity >= self.cfg.yawn_min_continuity_ratio
            and mean_abs_step <= self.cfg.yawn_max_oscillation_std
        )

    def update(self, metrics: GeometryMetrics, profile: CalibrationProfile) -> List[DMSEvent]:
        """Process one GeometryMetrics frame and return any newly emitted DMSEvents."""
        ts = metrics.timestamp_monotonic
        if self._start_session_ts is None:
            self._start_session_ts = ts

        emitted: List[DMSEvent] = []
        current_active: List[str] = []
        use_hysteresis = self.cfg.mode == "proposed_adaptive"

        # 1) Handle missing face with short grace period (does not falsely trigger drowsiness)
        if not metrics.face_detected:
            lost_active, lost_dur = self._update_condition_hysteresis(
                self._face_lost, enter_cond=True, stay_cond=True, ts=ts
            )
            if lost_active and lost_dur >= self.cfg.face_lost_alert_sec:
                current_active.append("FACE_OCCLUDED_OR_LOST")
                if self._can_emit("FACE_OCCLUDED_OR_LOST", ts):
                    emitted.append(
                        self._make_event("FACE_OCCLUDED_OR_LOST", "MEDIUM", lost_dur, metrics, profile)
                    )

            # Beyond grace period, reset active physiological timers so old durations don't carry over
            if lost_dur > self.cfg.face_lost_grace_sec:
                self._eye = _ConditionState()
                self._yawn = _ConditionState()
                self._distraction = _ConditionState()
                self._mar_episode_samples.clear()

            self.active_alerts = current_active
            return emitted

        # Face is present: clear face-lost timer
        self._face_lost = _ConditionState()
        self._last_valid_face_ts = ts

        # 2) Eye Closure / Drowsiness (EAR)
        ear_val = metrics.ear_fused if use_hysteresis else metrics.ear_raw
        eye_enter = metrics.eye_metrics_valid and (ear_val < profile.ear_enter)
        eye_stay = metrics.eye_metrics_valid and (
            (ear_val < profile.ear_exit) if use_hysteresis else (ear_val < profile.ear_enter)
        )
        eye_active, eye_dur = self._update_condition_hysteresis(self._eye, eye_enter, eye_stay, ts)
        if eye_active and self._duration_reached(self._eye, eye_dur, self.cfg.drowsy_eye_duration_sec):
            current_active.append("DROWSY_EYE")
            if self._can_emit("DROWSY_EYE", ts):
                emitted.append(self._make_event("DROWSY_EYE", "HIGH", eye_dur, metrics, profile))

        # 3) Yawning (MAR) with Talking Oscillation Guard
        mar_val = metrics.mar_smoothed if use_hysteresis else metrics.mar_raw
        yawn_enter = mar_val > profile.mar_enter
        yawn_stay = (mar_val > profile.mar_exit) if use_hysteresis else (mar_val > profile.mar_enter)
        yawn_active, yawn_dur = self._update_condition_hysteresis(self._yawn, yawn_enter, yawn_stay, ts)
        if yawn_active:
            self._mar_episode_samples.append(mar_val)
            if self._duration_reached(self._yawn, yawn_dur, self.cfg.yawn_duration_sec) and self._is_genuine_yawn(profile):
                current_active.append("YAWN")
                if self._can_emit("YAWN", ts):
                    emitted.append(self._make_event("YAWN", "MEDIUM", yawn_dur, metrics, profile))
        else:
            self._mar_episode_samples.clear()

        # 4) Head Pose Distraction (Yaw left/right or Pitch nodding down/up)
        if metrics.pose_valid:
            yaw_delta = metrics.yaw_deg - profile.yaw_baseline_deg
            pitch_delta = metrics.pitch_deg - profile.pitch_baseline_deg
            dist_enter = (
                abs(yaw_delta) > profile.yaw_delta_deg
                or pitch_delta < profile.pitch_down_deg
                or pitch_delta > profile.pitch_up_deg
            )
            if use_hysteresis:
                dist_stay = (
                    abs(yaw_delta) > profile.yaw_exit_deg
                    or pitch_delta < profile.pitch_down_exit_deg
                    or pitch_delta > profile.pitch_up_exit_deg
                )
            else:
                dist_stay = dist_enter

            dist_active, dist_dur = self._update_condition_hysteresis(
                self._distraction, dist_enter, dist_stay, ts
            )
            if dist_active and self._duration_reached(self._distraction, dist_dur, self.cfg.distraction_duration_sec):
                current_active.append("DISTRACTION_HEAD")
                if self._can_emit("DISTRACTION_HEAD", ts):
                    emitted.append(self._make_event("DISTRACTION_HEAD", "HIGH", dist_dur, metrics, profile))
        else:
            self._distraction = _ConditionState()

        # 5) Rolling PERCLOS Fatigue Check (after warmup elapsed)
        session_elapsed = ts - self._start_session_ts
        if (
            self.cfg.mode == "proposed_adaptive"
            and session_elapsed >= self.cfg.perclos_min_elapsed_sec
            and metrics.perclos >= self.cfg.perclos_alert_threshold
        ):
            current_active.append("PERCLOS_FATIGUE")
            if self._can_emit("PERCLOS_FATIGUE", ts):
                emitted.append(
                    self._make_event("PERCLOS_FATIGUE", "HIGH", session_elapsed, metrics, profile)
                )

        self.active_alerts = current_active
        return emitted
