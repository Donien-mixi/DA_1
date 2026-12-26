"""MediaPipe Tasks Face Landmarker backend optimized for Raspberry Pi 5 CPU."""

from __future__ import annotations

import time
from pathlib import Path

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

from dms.config import PerceptionConfig, PreprocessConfig
from dms.perception.base import BaseFaceAnalyzer
from dms.perception.preprocess import FramePreprocessor
from dms.types import FaceObservation


class MediaPipeFaceAnalyzer(BaseFaceAnalyzer):
    """Offline MediaPipe Face Landmarker (float16 .task) with blendshapes disabled for CPU speed."""

    def __init__(
        self,
        perception_cfg: PerceptionConfig,
        preprocess_cfg: PreprocessConfig | None = None,
        repo_root: Path | None = None,
    ) -> None:
        model_path = Path(perception_cfg.model_path)
        if not model_path.is_absolute() and repo_root is not None:
            model_path = repo_root / model_path
        if not model_path.exists():
            raise FileNotFoundError(
                f"MediaPipe model not found at {model_path}. See models/README.md to download face_landmarker.task."
            )

        self._preprocessor = FramePreprocessor(preprocess_cfg or PreprocessConfig())
        options = vision.FaceLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.IMAGE,
            num_faces=int(perception_cfg.num_faces),
            min_face_detection_confidence=float(perception_cfg.min_face_detection_confidence),
            min_face_presence_confidence=float(perception_cfg.min_face_presence_confidence),
            min_tracking_confidence=float(perception_cfg.min_tracking_confidence),
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=False,
        )
        self._landmarker = vision.FaceLandmarker.create_from_options(options)

    def analyze(self, frame_bgr: np.ndarray) -> FaceObservation:
        orig_h, orig_w = frame_bgr.shape[:2]
        t0 = time.perf_counter()
        rgb = self._preprocessor.prepare_rgb(frame_bgr)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect(mp_image)
        infer_ms = (time.perf_counter() - t0) * 1000.0

        if not result.face_landmarks:
            return FaceObservation(detected=False, inference_ms=infer_ms)

        lm_list = result.face_landmarks[0]
        lm_norm = np.array([[p.x, p.y, p.z] for p in lm_list], dtype=np.float32)
        lm_px = np.empty((len(lm_list), 2), dtype=np.float32)
        lm_px[:, 0] = lm_norm[:, 0] * float(orig_w)
        lm_px[:, 1] = lm_norm[:, 1] * float(orig_h)

        x_min = max(0, int(np.min(lm_px[:, 0])))
        y_min = max(0, int(np.min(lm_px[:, 1])))
        x_max = min(orig_w - 1, int(np.max(lm_px[:, 0])))
        y_max = min(orig_h - 1, int(np.max(lm_px[:, 1])))

        return FaceObservation(
            detected=True,
            landmarks_px=lm_px,
            landmarks_norm=lm_norm,
            bbox_xyxy=(x_min, y_min, x_max, y_max),
            inference_ms=infer_ms,
        )

    def close(self) -> None:
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None
