"""Unit tests for DMS geometry: EAR, Pose-Aware Fusion, MAR, Head Pose solvePnP, One-Euro & PERCLOS."""

import math

import cv2
import numpy as np
import pytest

from dms.geometry.filters import OneEuroFilter, TimeWeightedPerclos
from dms.geometry.metrics import (
    CANONICAL_3D_FACE_MODEL,
    MAR_HORIZONTAL_INDICES,
    MAR_VERTICAL_PAIRS,
    PNP_6_INDICES,
    compute_ear,
    compute_mar,
    estimate_head_pose,
    fuse_pose_aware_ear,
)


def test_compute_ear_open_vs_closed() -> None:
    open_eye = np.array([[0, 0], [10, 6], [20, 6], [30, 0], [20, -6], [10, -6]], dtype=np.float64)
    closed_eye = np.array([[0, 0], [10, 1], [20, 1], [30, 0], [20, -1], [10, -1]], dtype=np.float64)
    ear_open = compute_ear(open_eye)
    ear_closed = compute_ear(closed_eye)
    assert ear_open > 0.35
    assert ear_closed < 0.08
    assert ear_open > ear_closed * 4.0


def test_compute_ear_degenerate_zero_width() -> None:
    pts = np.zeros((6, 2), dtype=np.float64)
    assert compute_ear(pts) == 0.0


def test_pose_aware_ear_fusion_prevents_mirror_check_drop() -> None:
    # Looking straight: plain average
    fused_straight, valid_s = fuse_pose_aware_ear(0.30, 0.28, yaw_delta_deg=2.0)
    assert valid_s is True
    assert abs(fused_straight - 0.29) < 1e-6

    # Checking side mirror at 20 deg: far eye foreshortened to 0.14, near eye still 0.30
    fused_turn, valid_t = fuse_pose_aware_ear(0.30, 0.14, yaw_delta_deg=20.0)
    naive_avg = 0.5 * (0.30 + 0.14)
    assert valid_t is True
    assert fused_turn > naive_avg + 0.03  # Biased toward visible near eye

    # Deep turn > 26 deg: eye drowsiness check suppressed (hand off to head distraction)
    _, valid_deep = fuse_pose_aware_ear(0.30, 0.12, yaw_delta_deg=32.0)
    assert valid_deep is False


def test_compute_mar_closed_vs_yawn() -> None:
    lm = np.zeros((468, 2), dtype=np.float64)
    lm[MAR_HORIZONTAL_INDICES[0]] = [100.0, 200.0]
    lm[MAR_HORIZONTAL_INDICES[1]] = [200.0, 200.0]

    # Closed mouth: vertical separation 4px -> MAR = 0.04
    for top_i, bot_i in MAR_VERTICAL_PAIRS:
        lm[top_i] = [150.0, 198.0]
        lm[bot_i] = [150.0, 202.0]
    mar_closed = compute_mar(lm)
    assert mar_closed < 0.06

    # Wide yawn: vertical separation 70px -> MAR = 0.70
    for top_i, bot_i in MAR_VERTICAL_PAIRS:
        lm[top_i] = [150.0, 165.0]
        lm[bot_i] = [150.0, 235.0]
    mar_yawn = compute_mar(lm)
    assert mar_yawn > 0.65


def test_one_euro_filter_reduces_jitter_and_tracks_fast_turn() -> None:
    rng = np.random.default_rng(42)
    f = OneEuroFilter(min_cutoff=1.0, beta=0.1, d_cutoff=1.0)
    # 1) Stationary signal + high-freq noise
    noisy = [0.0 + float(rng.normal(0.0, 2.0)) for _ in range(60)]
    smoothed = [f.update(v, i / 30.0) for i, v in enumerate(noisy)]
    assert np.std(smoothed[10:]) < np.std(noisy[10:]) * 0.6

    # 2) Fast step turn to +35 deg should converge quickly within ~0.3s
    for i in range(60, 72):
        val = f.update(35.0, i / 30.0)
    assert val > 31.0


def test_time_weighted_perclos_fps_invariant() -> None:
    """Identical 30% closed-eye duration at 10 FPS and 30 FPS must yield identical PERCLOS."""
    p_10 = TimeWeightedPerclos(window_sec=10.0)
    p_30 = TimeWeightedPerclos(window_sec=10.0)

    for k in range(101):  # 0..10s at 10 FPS; closed during [0, 3.0s]
        t = k / 10.0
        p_10.update(t, is_closed=(t <= 3.0))

    for k in range(301):  # 0..10s at 30 FPS; closed during [0, 3.0s]
        t = k / 30.0
        p_30.update(t, is_closed=(t <= 3.0))

    assert abs(p_10.value - 0.30) < 0.02
    assert abs(p_30.value - 0.30) < 0.02
    assert abs(p_10.value - p_30.value) < 0.015


@pytest.mark.parametrize(
    "true_pitch,true_yaw,true_roll",
    [
        (0.0, 0.0, 0.0),
        (-22.0, 0.0, 0.0),
        (0.0, 28.0, 0.0),
        (0.0, -25.0, 0.0),
    ],
)
def test_estimate_head_pose_recovers_synthetic_projection(
    true_pitch: float, true_yaw: float, true_roll: float
) -> None:
    w, h = 640, 480
    focal = float(max(w, h))
    cam_mtx = np.array([[focal, 0.0, w / 2.0], [0.0, focal, h / 2.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    dist = np.zeros((4, 1), dtype=np.float64)

    rx, ry, rz = map(math.radians, (true_pitch, true_yaw, true_roll))
    Rx = np.array([[1, 0, 0], [0, math.cos(rx), -math.sin(rx)], [0, math.sin(rx), math.cos(rx)]])
    Ry = np.array([[math.cos(ry), 0, math.sin(ry)], [0, 1, 0], [-math.sin(ry), 0, math.cos(ry)]])
    Rz = np.array([[math.cos(rz), -math.sin(rz), 0], [math.sin(rz), math.cos(rz), 0], [0, 0, 1]])
    rmat = Rz @ Ry @ Rx
    rvec, _ = cv2.Rodrigues(rmat)
    tvec = np.array([[0.0], [0.0], [500.0]], dtype=np.float64)

    proj, _ = cv2.projectPoints(CANONICAL_3D_FACE_MODEL, rvec, tvec, cam_mtx, dist)
    lm = np.zeros((468, 2), dtype=np.float64)
    for pt_2d, idx in zip(proj.reshape(-1, 2), PNP_6_INDICES):
        lm[idx] = pt_2d

    pose = estimate_head_pose(lm, w, h)
    assert pose.valid is True
    assert abs(pose.pitch_deg - true_pitch) < 3.0
    assert abs(pose.yaw_deg - true_yaw) < 3.0
    assert abs(pose.roll_deg - true_roll) < 3.0
