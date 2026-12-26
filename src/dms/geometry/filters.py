"""Signal smoothing (One-Euro Filter, Casiez et al., CHI 2012) and Time-Weighted PERCLOS."""

from __future__ import annotations

import math
from collections import deque
from typing import Deque, Optional, Tuple


class OneEuroFilter:
    """Adaptive speed-based low-pass filter (Casiez et al., ACM CHI 2012).

    Strongly attenuates high-frequency jitter (e.g., cabin vibration) at low velocity
    while raising cutoff frequency during fast head turns to minimize tracking lag.
    """

    def __init__(
        self,
        min_cutoff: float = 1.0,
        beta: float = 0.08,
        d_cutoff: float = 1.0,
    ) -> None:
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self._x_prev: Optional[float] = None
        self._dx_prev: float = 0.0
        self._t_prev: Optional[float] = None

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * math.pi * max(cutoff, 1e-6))
        return 1.0 / (1.0 + tau / max(dt, 1e-6))

    def reset(self) -> None:
        self._x_prev = None
        self._dx_prev = 0.0
        self._t_prev = None

    def update(self, value: float, timestamp_sec: float) -> float:
        if self._x_prev is None or self._t_prev is None:
            self._x_prev = float(value)
            self._dx_prev = 0.0
            self._t_prev = float(timestamp_sec)
            return float(value)

        dt = float(timestamp_sec) - self._t_prev
        if dt <= 1e-6:
            return self._x_prev

        dx = (float(value) - self._x_prev) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * self._dx_prev

        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._alpha(cutoff, dt)
        x_hat = a * float(value) + (1.0 - a) * self._x_prev

        self._x_prev = x_hat
        self._dx_prev = dx_hat
        self._t_prev = float(timestamp_sec)
        return x_hat


class TimeWeightedPerclos:
    """Sliding-window time-weighted PERCLOS (Wierwille et al., NHTSA P80).

    Invariant to frame rate fluctuations (10 FPS vs 30 FPS) because every sample
    is weighted by its real elapsed duration `dt` in monotonic seconds.
    """

    def __init__(self, window_sec: float = 60.0, max_dt_sec: float = 0.5) -> None:
        self.window_sec = float(window_sec)
        self.max_dt_sec = float(max_dt_sec)
        self._samples: Deque[Tuple[float, float, bool]] = deque()
        self._last_ts: Optional[float] = None
        self._closed_dur: float = 0.0
        self._total_dur: float = 0.0

    def reset(self) -> None:
        self._samples.clear()
        self._last_ts = None
        self._closed_dur = 0.0
        self._total_dur = 0.0

    def update(self, timestamp_sec: float, is_closed: bool, valid: bool = True) -> float:
        ts = float(timestamp_sec)
        if self._last_ts is not None and valid:
            dt = ts - self._last_ts
            if 0.0 < dt <= self.max_dt_sec:
                self._samples.append((ts, dt, bool(is_closed)))
                self._total_dur += dt
                if is_closed:
                    self._closed_dur += dt
        self._last_ts = ts

        cutoff_ts = ts - self.window_sec
        while self._samples and self._samples[0][0] < cutoff_ts:
            _, old_dt, old_closed = self._samples.popleft()
            self._total_dur = max(0.0, self._total_dur - old_dt)
            if old_closed:
                self._closed_dur = max(0.0, self._closed_dur - old_dt)

        return self.value

    @property
    def total_observed_sec(self) -> float:
        return self._total_dur

    @property
    def value(self) -> float:
        if self._total_dur <= 1e-6:
            return 0.0
        return min(1.0, max(0.0, self._closed_dur / self._total_dur))
