"""End-to-end DMS orchestration pipeline (Capture -> Perception -> Geometry -> Calibration -> FSM -> Alert/Log)."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import cv2

from dms.alerts import AlertNotifier
from dms.calibration import SubjectCalibrator
from dms.capture import FrameSource, SyntheticFrameSource, create_frame_source
from dms.config import DMSConfig
from dms.events import DMSEventFSM
from dms.geometry import GeometryExtractor
from dms.logging import OfflineEventLogger
from dms.perception import BaseFaceAnalyzer, MediaPipeFaceAnalyzer, MockFaceAnalyzer
from dms.types import DMSEvent
from dms.visualization import draw_hud


class DMSPipeline:
    """Runs the complete offline DMS loop on either Windows PC or Raspberry Pi 5."""

    def __init__(
        self,
        cfg: DMSConfig,
        repo_root: Path,
        session_id: Optional[str] = None,
        source: Optional[FrameSource] = None,
        analyzer: Optional[BaseFaceAnalyzer] = None,
    ) -> None:
        self.cfg = cfg
        self.repo_root = repo_root
        self.session_id = session_id or f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{cfg.profile}"

        self.source = source or create_frame_source(cfg.capture)
        if analyzer is not None:
            self.analyzer = analyzer
        elif cfg.perception.backend == "mock":
            self.analyzer = MockFaceAnalyzer()
        else:
            self.analyzer = MediaPipeFaceAnalyzer(cfg.perception, cfg.preprocess, repo_root=repo_root)

        self.geometry = GeometryExtractor(
            cfg.geometry,
            pose_compensation_enabled=(cfg.events.mode == "proposed_adaptive"),
        )
        self.calibrator = SubjectCalibrator(cfg.calibration, cfg.thresholds_fallback)
        self.fsm = DMSEventFSM(cfg.events, session_id=self.session_id)
        self.notifier = AlertNotifier(cfg.alerts, repo_root=repo_root)
        self.logger = OfflineEventLogger(
            output_dir=repo_root / cfg.logging.output_dir,
            session_id=self.session_id,
            enabled=cfg.logging.enable_jsonl,
        )

    def run(self, max_frames: Optional[int] = None, show_window: Optional[bool] = None) -> List[DMSEvent]:
        use_gui = self.cfg.visualization.show_window if show_window is None else show_window
        all_events: List[DMSEvent] = []
        processed = 0
        fps_ema = 0.0
        prev_wall = time.monotonic()

        try:
            with self.source:
                while max_frames is None or processed < max_frames:
                    pkt = self.source.read()
                    if pkt is None:
                        break

                    obs = self.analyzer.analyze(pkt.frame_bgr)
                    profile = self.calibrator.profile
                    yaw_base = profile.yaw_baseline_deg if profile else 0.0
                    ear_th = profile.ear_enter if profile else self.cfg.thresholds_fallback.ear_enter
                    self.geometry.pose_compensation_enabled = (
                        self.cfg.events.mode == "proposed_adaptive" and profile is not None
                    )

                    metrics = self.geometry.extract(
                        obs,
                        timestamp_monotonic=pkt.timestamp_monotonic,
                        image_w=pkt.width,
                        image_h=pkt.height,
                        yaw_baseline_deg=yaw_base,
                        ear_closed_threshold=ear_th,
                    )

                    if not self.calibrator.is_ready:
                        profile = self.calibrator.update(metrics)
                        state_label = "CALIBRATING"
                        step_events: List[DMSEvent] = []
                    else:
                        assert profile is not None
                        step_events = self.fsm.update(metrics, profile)
                        state_label = "ALERT" if self.fsm.active_alerts else "NORMAL"

                    for ev in step_events:
                        all_events.append(ev)
                        self.logger.log_event(ev)
                        self.notifier.notify(ev)

                    now_wall = time.monotonic()
                    dt_wall = max(1e-4, now_wall - prev_wall)
                    prev_wall = now_wall
                    inst_fps = 1.0 / dt_wall
                    fps_ema = inst_fps if fps_ema == 0.0 else (0.85 * fps_ema + 0.15 * inst_fps)
                    processed += 1

                    if use_gui:
                        hud = draw_hud(
                            pkt.frame_bgr,
                            obs,
                            metrics,
                            profile,
                            state_label=state_label,
                            active_alerts=self.fsm.active_alerts,
                            fps=fps_ema,
                            draw_landmarks=self.cfg.visualization.draw_landmarks,
                        )
                        cv2.imshow(self.cfg.visualization.window_name, hud)
                        key = cv2.waitKey(1) & 0xFF
                        if key in (ord("q"), 27):
                            break
                        if key == ord("c"):
                            self.calibrator.reset()
                            self.fsm.reset()
        finally:
            if use_gui:
                cv2.destroyAllWindows()
            self.analyzer.close()
            self.notifier.close()
            self.logger.close()

        return all_events


def run_smoke_test(cfg: DMSConfig, repo_root: Path, log_session_id: str = "smoke_test") -> Path:
    """Headless deterministic smoke test proving full pipeline wiring & JSONL emission."""
    cfg.logging.enable_jsonl = True
    cfg.alerts.backend = "mock"
    cfg.calibration.enabled = False
    cfg.events.face_lost_alert_sec = 0.5

    source = SyntheticFrameSource(num_frames=30, width=320, height=240, fps=30.0)
    pipeline = DMSPipeline(
        cfg=cfg,
        repo_root=repo_root,
        session_id=log_session_id,
        source=source,
        analyzer=MediaPipeFaceAnalyzer(cfg.perception, cfg.preprocess, repo_root=repo_root),
    )
    events = pipeline.run(show_window=False)
    assert pipeline.logger.log_path is not None
    assert len(events) >= 1, "Expected at least one FACE_OCCLUDED_OR_LOST event on blank synthetic frames"
    return pipeline.logger.log_path
