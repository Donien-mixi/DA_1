"""Unit tests for capture sources (video replay & synthetic) and preprocessing."""

from pathlib import Path

import cv2
import numpy as np

from dms.capture.source import OpenCVFrameSource, SyntheticFrameSource
from dms.config import PreprocessConfig
from dms.perception.preprocess import FramePreprocessor


def test_synthetic_frame_source() -> None:
    with SyntheticFrameSource(num_frames=5, width=320, height=240, fps=20.0) as src:
        packets = []
        while True:
            pkt = src.read()
            if pkt is None:
                break
            packets.append(pkt)
    assert len(packets) == 5
    assert packets[0].timestamp_monotonic == 0.0
    assert abs(packets[-1].timestamp_monotonic - 0.2) < 1e-6


def test_opencv_video_replay_deterministic(tmp_path: Path) -> None:
    vid_path = tmp_path / "sample.avi"
    writer = cv2.VideoWriter(str(vid_path), cv2.VideoWriter_fourcc(*"MJPG"), 25.0, (160, 120))
    for i in range(10):
        frame = np.full((120, 160, 3), i * 20, dtype=np.uint8)
        writer.write(frame)
    writer.release()

    with OpenCVFrameSource(video_path=vid_path) as src:
        timestamps = []
        while True:
            pkt = src.read()
            if pkt is None:
                break
            assert pkt.width == 160 and pkt.height == 120
            timestamps.append(pkt.timestamp_monotonic)

    assert len(timestamps) == 10
    assert all(timestamps[i + 1] > timestamps[i] for i in range(len(timestamps) - 1))
    assert abs((timestamps[1] - timestamps[0]) - (1.0 / 25.0)) < 1e-4


def test_preprocessor_downscale_and_clahe() -> None:
    cfg = PreprocessConfig(inference_width=320, enable_clahe=True, clahe_clip_limit=2.0, clahe_tile_grid_size=8)
    prep = FramePreprocessor(cfg)
    bgr = np.random.randint(10, 60, size=(480, 640, 3), dtype=np.uint8)
    rgb = prep.prepare_rgb(bgr)
    assert rgb.shape == (240, 320, 3)
    assert rgb.dtype == np.uint8
