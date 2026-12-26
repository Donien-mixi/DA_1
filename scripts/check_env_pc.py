#!/usr/bin/env python3
"""Verify Windows PC development environment, MediaPipe FaceLandmarker model, and configs."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import onnxruntime as ort
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from dms.config import load_config  # noqa: E402


def main() -> int:
    cfg = load_config(REPO_ROOT / "configs" / "dev_pc.yaml")
    model_path = REPO_ROOT / cfg.perception.model_path
    if not model_path.exists():
        print(f"ERROR: model file missing: {model_path}")
        return 1

    sha256 = hashlib.sha256(model_path.read_bytes()).hexdigest().upper()

    options = vision.FaceLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.IMAGE,
        num_faces=cfg.perception.num_faces,
        output_face_blendshapes=False,
        output_facial_transformation_matrixes=False,
    )
    landmarker = vision.FaceLandmarker.create_from_options(options)
    try:
        dummy_rgb = np.zeros((240, 320, 3), dtype=np.uint8)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=dummy_rgb)
        res = landmarker.detect(mp_image)
        assert isinstance(res.face_landmarks, list)
    finally:
        landmarker.close()

    print(
        f"ENV_OK | python={sys.version.split()[0]} | cv2={cv2.__version__} | "
        f"mediapipe={mp.__version__} | ort={ort.__version__} | model_sha256={sha256[:12]}..."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
