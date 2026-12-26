"""Abstract perception interface allowing seamless swap between MediaPipe and PIPNet-98 ONNX."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

import numpy as np

from dms.types import FaceObservation


class BaseFaceAnalyzer(ABC):
    """Common interface for CPU-friendly face landmark backends."""

    @abstractmethod
    def analyze(self, frame_bgr: np.ndarray) -> FaceObservation:
        """Detect face landmarks on a BGR frame and return coordinates in original frame pixels."""

    @abstractmethod
    def close(self) -> None:
        """Release model/runtime resources."""

    def __enter__(self) -> "BaseFaceAnalyzer":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


class MockFaceAnalyzer(BaseFaceAnalyzer):
    """Deterministic analyzer returning a configured FaceObservation for unit/smoke testing."""

    def __init__(self, observation: Optional[FaceObservation] = None) -> None:
        self._observation = observation or FaceObservation(detected=False)

    def analyze(self, frame_bgr: np.ndarray) -> FaceObservation:
        return self._observation

    def close(self) -> None:
        return None
