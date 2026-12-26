"""Non-blocking local audio alert backend (PC winsound, RPi 5 aplay, or headless mock)."""

from __future__ import annotations

import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional

from dms.config import AlertsConfig
from dms.types import DMSEvent

EVENT_WAV_MAP: Dict[str, str] = {
    "DROWSY_EYE": "drowsy_alert.wav",
    "PERCLOS_FATIGUE": "drowsy_alert.wav",
    "YAWN": "yawn_alert.wav",
    "DISTRACTION_HEAD": "distraction_alert.wav",
    "FACE_OCCLUDED_OR_LOST": "face_lost_alert.wav",
}


class AlertNotifier:
    """Dispatches local alerts on a dedicated worker thread so FPS is never blocked."""

    def __init__(self, cfg: AlertsConfig, repo_root: Optional[Path] = None) -> None:
        self.cfg = cfg
        self.audio_dir = (repo_root / cfg.audio_dir) if repo_root else Path(cfg.audio_dir)
        self._queue: "queue.Queue[Optional[DMSEvent]]" = queue.Queue(maxsize=8)
        self._last_played: Dict[str, float] = {}
        self.triggered_history: List[str] = []
        self._thread: Optional[threading.Thread] = None

        if self.cfg.backend != "mock":
            self._thread = threading.Thread(target=self._worker, daemon=True, name="dms-audio")
            self._thread.start()

    def notify(self, event: DMSEvent) -> bool:
        now = time.monotonic()
        last = self._last_played.get(event.event_type)
        if last is not None and (now - last) < self.cfg.cooldown_sec:
            return False
        self._last_played[event.event_type] = now
        self.triggered_history.append(event.event_type)

        if self.cfg.backend == "mock":
            return True

        try:
            self._queue.put_nowait(event)
            return True
        except queue.Full:
            return False

    def _worker(self) -> None:
        while True:
            event = self._queue.get()
            if event is None:
                break
            self._play_event(event)

    def _play_event(self, event: DMSEvent) -> None:
        if self.cfg.backend == "pc_beep" and sys.platform == "win32":
            try:
                import winsound

                freq = 1200 if event.severity == "HIGH" else 880
                winsound.Beep(freq, 220)
            except Exception:
                pass
        elif self.cfg.backend == "aplay":
            wav_name = EVENT_WAV_MAP.get(event.event_type, "drowsy_alert.wav")
            wav_path = self.audio_dir / wav_name
            if wav_path.exists():
                subprocess.run(
                    ["aplay", "-q", str(wav_path)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )

    def close(self) -> None:
        if self._thread is not None:
            try:
                self._queue.put_nowait(None)
            except queue.Full:
                pass
            self._thread.join(timeout=1.0)
            self._thread = None
