"""Frame capture interfaces and backends (PC webcam, Video replay, RPi 5 Picamera2)."""

from .source import (
    FrameSource,
    OpenCVFrameSource,
    PiCamera2FrameSource,
    SyntheticFrameSource,
    create_frame_source,
)

__all__ = [
    "FrameSource",
    "OpenCVFrameSource",
    "PiCamera2FrameSource",
    "SyntheticFrameSource",
    "create_frame_source",
]
