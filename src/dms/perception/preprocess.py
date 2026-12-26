"""Lightweight preprocessing for Raspberry Pi 5 CPU & NoIR/IR 850nm illumination stability."""

from __future__ import annotations

import cv2
import numpy as np

from dms.config import PreprocessConfig


class FramePreprocessor:
    """Optional inference downscaling and luminance CLAHE for IR/low-light resilience."""

    def __init__(self, cfg: PreprocessConfig) -> None:
        self.cfg = cfg
        grid = max(2, int(cfg.clahe_tile_grid_size))
        self._clahe = (
            cv2.createCLAHE(clipLimit=float(cfg.clahe_clip_limit), tileGridSize=(grid, grid))
            if cfg.enable_clahe
            else None
        )

    def prepare_rgb(self, frame_bgr: np.ndarray) -> np.ndarray:
        """Return preprocessed RGB frame suitable for landmark inference."""
        work = frame_bgr
        h, w = work.shape[:2]
        target_w = int(self.cfg.inference_width)
        if target_w > 0 and w > target_w:
            scale = target_w / float(w)
            new_h = max(1, int(round(h * scale)))
            work = cv2.resize(work, (target_w, new_h), interpolation=cv2.INTER_LINEAR)

        if self._clahe is not None:
            ycrcb = cv2.cvtColor(work, cv2.COLOR_BGR2YCrCb)
            ycrcb[:, :, 0] = self._clahe.apply(ycrcb[:, :, 0])
            work = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)

        return cv2.cvtColor(work, cv2.COLOR_BGR2RGB)
