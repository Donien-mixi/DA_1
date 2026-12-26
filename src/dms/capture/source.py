"""Zero-lag threaded camera capture and deterministic video replay sources."""

from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Callable, Optional

import cv2
import numpy as np

from dms.config import CaptureConfig
from dms.types import FramePacket


class FrameSource(ABC):
    """Abstract frame source interface shared between PC and Raspberry Pi 5."""

    @abstractmethod
    def open(self) -> None:
        """Open camera or video stream."""

    @abstractmethod
    def read(self) -> Optional[FramePacket]:
        """Return next FramePacket or None when stream ends."""

    @abstractmethod
    def close(self) -> None:
        """Release underlying capture resources."""

    def __enter__(self) -> "FrameSource":
        self.open()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


class OpenCVFrameSource(FrameSource):
    """OpenCV capture supporting threaded zero-lag live camera & sequential video replay."""

    def __init__(
        self,
        device_id: int = 0,
        video_path: Optional[str | Path] = None,
        width: int = 640,
        height: int = 480,
        target_fps: int = 30,
        threaded: bool = True,
        flip_horizontal: bool = False,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.device_id = device_id
        self.video_path = Path(video_path) if video_path else None
        self.width = width
        self.height = height
        self.target_fps = target_fps
        self.threaded = threaded and self.video_path is None  # Never drop frames on offline video replay
        self.flip_horizontal = flip_horizontal
        self.clock = clock

        self._cap: Optional[cv2.VideoCapture] = None
        self._frame_index = 0
        self._source_fps = float(target_fps)
        self._lock = threading.Lock()
        self._latest_packet: Optional[FramePacket] = None
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def open(self) -> None:
        if self.video_path is not None:
            if not self.video_path.exists():
                raise FileNotFoundError(f"Video file not found: {self.video_path}")
            self._cap = cv2.VideoCapture(str(self.video_path))
        else:
            self._cap = cv2.VideoCapture(self.device_id)
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self._cap.set(cv2.CAP_PROP_FPS, self.target_fps)
            self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if not self._cap.isOpened():
            src = str(self.video_path) if self.video_path else f"device_id={self.device_id}"
            raise RuntimeError(f"Failed to open OpenCV capture source: {src}")

        fps = self._cap.get(cv2.CAP_PROP_FPS)
        self._source_fps = float(fps) if fps and fps > 1.0 else float(self.target_fps)
        self._frame_index = 0

        if self.threaded:
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._capture_loop, daemon=True, name="dms-capture")
            self._thread.start()

    def _capture_loop(self) -> None:
        while not self._stop_event.is_set() and self._cap is not None:
            ok, frame = self._cap.read()
            if not ok or frame is None:
                time.sleep(0.005)
                continue
            if self.flip_horizontal:
                frame = cv2.flip(frame, 1)
            self._frame_index += 1
            h, w = frame.shape[:2]
            pkt = FramePacket(
                frame_bgr=frame,
                timestamp_monotonic=self.clock(),
                frame_index=self._frame_index,
                width=w,
                height=h,
                source_fps=self._source_fps,
            )
            with self._lock:
                self._latest_packet = pkt

    def read(self) -> Optional[FramePacket]:
        if self._cap is None:
            raise RuntimeError("FrameSource.open() must be called before read()")

        if self.threaded:
            deadline = self.clock() + 1.0
            while self.clock() < deadline:
                with self._lock:
                    if self._latest_packet is not None:
                        pkt = self._latest_packet
                        self._latest_packet = None
                        return pkt
                time.sleep(0.002)
            return None

        ok, frame = self._cap.read()
        if not ok or frame is None:
            return None
        if self.flip_horizontal:
            frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        if self.video_path is not None:
            ts = self._frame_index / self._source_fps
        else:
            ts = self.clock()
        self._frame_index += 1
        return FramePacket(
            frame_bgr=frame,
            timestamp_monotonic=ts,
            frame_index=self._frame_index,
            width=w,
            height=h,
            source_fps=self._source_fps,
        )

    def close(self) -> None:
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
        if self._cap is not None:
            self._cap.release()
            self._cap = None


class PiCamera2FrameSource(FrameSource):
    """Raspberry Pi 5 CSI NoIR Camera backend using apt-installed picamera2 (lazy import)."""

    def __init__(
        self,
        width: int = 640,
        height: int = 480,
        target_fps: int = 30,
        flip_horizontal: bool = False,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.width = width
        self.height = height
        self.target_fps = target_fps
        self.flip_horizontal = flip_horizontal
        self.clock = clock
        self._picam2 = None
        self._frame_index = 0

    def open(self) -> None:
        try:
            from picamera2 import Picamera2  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "picamera2 is only available on Raspberry Pi OS (install python3-picamera2 and use --system-site-packages)"
            ) from exc

        self._picam2 = Picamera2()
        config = self._picam2.create_video_configuration(
            main={"size": (self.width, self.height), "format": "RGB888"},
            controls={"FrameRate": self.target_fps},
        )
        self._picam2.configure(config)
        self._picam2.start()
        self._frame_index = 0

    def read(self) -> Optional[FramePacket]:
        if self._picam2 is None:
            raise RuntimeError("PiCamera2FrameSource.open() must be called before read()")
        frame_rgb = self._picam2.capture_array()
        frame_bgr = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGR)
        if self.flip_horizontal:
            frame_bgr = cv2.flip(frame_bgr, 1)
        self._frame_index += 1
        h, w = frame_bgr.shape[:2]
        return FramePacket(
            frame_bgr=frame_bgr,
            timestamp_monotonic=self.clock(),
            frame_index=self._frame_index,
            width=w,
            height=h,
            source_fps=float(self.target_fps),
        )

    def close(self) -> None:
        if self._picam2 is not None:
            self._picam2.stop()
            self._picam2.close()
            self._picam2 = None


class SyntheticFrameSource(FrameSource):
    """Deterministic in-memory frame generator for headless smoke tests and CI."""

    def __init__(self, num_frames: int = 30, width: int = 640, height: int = 480, fps: float = 30.0) -> None:
        self.num_frames = num_frames
        self.width = width
        self.height = height
        self.fps = fps
        self._idx = 0

    def open(self) -> None:
        self._idx = 0

    def read(self) -> Optional[FramePacket]:
        if self._idx >= self.num_frames:
            return None
        frame = np.full((self.height, self.width, 3), 64, dtype=np.uint8)
        pkt = FramePacket(
            frame_bgr=frame,
            timestamp_monotonic=self._idx / self.fps,
            frame_index=self._idx + 1,
            width=self.width,
            height=self.height,
            source_fps=self.fps,
        )
        self._idx += 1
        return pkt

    def close(self) -> None:
        return None


def create_frame_source(cfg: CaptureConfig, video_override: Optional[str] = None) -> FrameSource:
    video_path = video_override or cfg.video_path
    if video_path or cfg.backend == "video":
        return OpenCVFrameSource(
            video_path=video_path,
            width=cfg.width,
            height=cfg.height,
            target_fps=cfg.target_fps,
            threaded=False,
            flip_horizontal=cfg.flip_horizontal,
        )
    if cfg.backend == "picamera2":
        return PiCamera2FrameSource(
            width=cfg.width,
            height=cfg.height,
            target_fps=cfg.target_fps,
            flip_horizontal=cfg.flip_horizontal,
        )
    if cfg.backend == "synthetic":
        return SyntheticFrameSource(width=cfg.width, height=cfg.height, fps=float(cfg.target_fps))
    return OpenCVFrameSource(
        device_id=cfg.device_id,
        width=cfg.width,
        height=cfg.height,
        target_fps=cfg.target_fps,
        threaded=cfg.threaded,
        flip_horizontal=cfg.flip_horizontal,
    )
