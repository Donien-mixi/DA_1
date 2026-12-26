"""Event-level DMS evaluation engine (Event Recall, Precision, FPR/hour, Detection Latency & Ablation)."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from dms.calibration import SubjectCalibrator
from dms.config import DMSConfig
from dms.events import DMSEventFSM
from dms.geometry.filters import OneEuroFilter, TimeWeightedPerclos
from dms.geometry.metrics import fuse_pose_aware_ear
from dms.types import DMSEvent, GeometryMetrics

EVALUATED_EVENT_TYPES = ("DROWSY_EYE", "YAWN", "DISTRACTION_HEAD")
VALID_ANNOTATION_TYPES = (
    "CALIBRATION",
    "DROWSY_EYE",
    "YAWN",
    "DISTRACTION_HEAD",
    "HARD_NEGATIVE_MIRROR",
    "HARD_NEGATIVE_TALK",
)


@dataclass
class GroundTruthEvent:
    event_id: str
    event_type: str
    start_sec: float
    end_sec: float
    notes: str = ""


@dataclass
class ClipEvaluationResult:
    clip_id: str
    subject_id: str
    lighting: str
    glasses: str
    duration_sec: float
    tp: int
    fn: int
    fp: int
    latencies_sec: List[float]
    per_type: Dict[str, Dict[str, int]]


def load_annotations(annotation_path: Path) -> List[GroundTruthEvent]:
    events: List[GroundTruthEvent] = []
    with annotation_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            events.append(
                GroundTruthEvent(
                    event_id=str(row["event_id"]),
                    event_type=str(row["event_type"]).strip(),
                    start_sec=float(row["start_sec"]),
                    end_sec=float(row["end_sec"]),
                    notes=str(row.get("notes", "")),
                )
            )
    return events


def match_events_to_ground_truth(
    predicted_events: Sequence[DMSEvent],
    gt_annotations: Sequence[GroundTruthEvent],
    tolerance_sec: float = 1.5,
    fp_merge_window_sec: float = 3.0,
    evaluated_types: Sequence[str] = EVALUATED_EVENT_TYPES,
) -> Tuple[int, int, int, List[float], Dict[str, Dict[str, int]]]:
    """Match predicted DMS alerts against timestamped ground-truth intervals.

    Rules (matching dms-dataset-collection-labeling skill):
      - Evaluates `evaluated_types` (default: DROWSY_EYE, YAWN, DISTRACTION_HEAD;
        may be restricted to annotated types on datasets like DMD drowsiness).
      - TP: at least one predicted event of same `event_type` occurs in
        [gt.start_sec, gt.end_sec + tolerance_sec]. Detection latency = first_match_ts - gt.start_sec.
      - Unmatched predicted events outside any matching GT interval are clustered by
        `fp_merge_window_sec` per event_type so repeated alerts in one cooldown window count cleanly.
    """
    active_types = tuple(evaluated_types)
    gt_hazards = [g for g in gt_annotations if g.event_type in active_types]
    pred_hazards = sorted(
        [p for p in predicted_events if p.event_type in active_types],
        key=lambda e: e.monotonic_sec,
    )

    per_type: Dict[str, Dict[str, int]] = {t: {"tp": 0, "fn": 0, "fp": 0} for t in EVALUATED_EVENT_TYPES}
    matched_pred_indices = set()
    latencies: List[float] = []
    tp_total = 0
    fn_total = 0

    for gt in gt_hazards:
        best_idx: Optional[int] = None
        for idx, pred in enumerate(pred_hazards):
            if pred.event_type != gt.event_type:
                continue
            if gt.start_sec <= pred.monotonic_sec <= (gt.end_sec + tolerance_sec):
                matched_pred_indices.add(idx)
                if best_idx is None:
                    best_idx = idx
        if best_idx is not None:
            tp_total += 1
            per_type[gt.event_type]["tp"] += 1
            latencies.append(max(0.0, pred_hazards[best_idx].monotonic_sec - gt.start_sec))
        else:
            fn_total += 1
            per_type[gt.event_type]["fn"] += 1

    # Cluster unmatched predictions into FP episodes
    fp_total = 0
    last_fp_ts: Dict[str, float] = {}
    for idx, pred in enumerate(pred_hazards):
        if idx in matched_pred_indices:
            continue
        prev = last_fp_ts.get(pred.event_type)
        if prev is None or (pred.monotonic_sec - prev) >= fp_merge_window_sec:
            fp_total += 1
            per_type[pred.event_type]["fp"] += 1
            last_fp_ts[pred.event_type] = pred.monotonic_sec

    return tp_total, fn_total, fp_total, latencies, per_type


def replay_metrics_csv(
    metrics_csv_path: Path,
    cfg: DMSConfig,
    pose_compensation_enabled: bool = True,
    session_id: str = "eval",
) -> List[DMSEvent]:
    """Run Calibration + Geometry smoothing/fusion + Monotonic FSM over a per-frame metrics CSV."""
    calibrator = SubjectCalibrator(cfg.calibration, cfg.thresholds_fallback)
    fsm = DMSEventFSM(cfg.events, session_id=session_id)

    use_smoothing = cfg.events.mode == "proposed_adaptive"
    ear_filter = OneEuroFilter(cfg.geometry.one_euro_min_cutoff, cfg.geometry.one_euro_beta, cfg.geometry.one_euro_d_cutoff)
    mar_filter = OneEuroFilter(cfg.geometry.one_euro_min_cutoff, cfg.geometry.one_euro_beta, cfg.geometry.one_euro_d_cutoff)
    pitch_filter = OneEuroFilter(cfg.geometry.one_euro_min_cutoff, cfg.geometry.one_euro_beta, cfg.geometry.one_euro_d_cutoff)
    yaw_filter = OneEuroFilter(cfg.geometry.one_euro_min_cutoff, cfg.geometry.one_euro_beta, cfg.geometry.one_euro_d_cutoff)
    perclos_tracker = TimeWeightedPerclos(window_sec=cfg.geometry.perclos_window_sec)

    emitted_all: List[DMSEvent] = []
    with metrics_csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            ts = float(row["timestamp_monotonic"])
            detected = row["face_detected"].strip().lower() in ("1", "true", "yes")
            if not detected:
                perclos = perclos_tracker.update(ts, is_closed=False, valid=False)
                gm = GeometryMetrics(timestamp_monotonic=ts, face_detected=False, perclos=perclos)
            else:
                ear_l = float(row["ear_left"])
                ear_r = float(row["ear_right"])
                ear_raw = 0.5 * (ear_l + ear_r)
                mar_raw = float(row["mar_raw"])
                pitch_raw = float(row["pitch_deg"])
                yaw_raw = float(row["yaw_deg"])
                roll_raw = float(row.get("roll_deg", 0.0))

                if use_smoothing:
                    pitch_val = pitch_filter.update(pitch_raw, ts)
                    yaw_val = yaw_filter.update(yaw_raw, ts)
                else:
                    pitch_val = pitch_raw
                    yaw_val = yaw_raw

                profile_cur = calibrator.profile
                # Only apply pose-aware eye suppression AFTER yaw_baseline is calibrated
                if pose_compensation_enabled and profile_cur is not None:
                    ear_pose, eye_valid = fuse_pose_aware_ear(
                        ear_image_left=ear_r,
                        ear_image_right=ear_l,
                        yaw_delta_deg=yaw_val - profile_cur.yaw_baseline_deg,
                        compensation_start_deg=cfg.geometry.pose_yaw_compensation_start_deg,
                        suppress_deg=cfg.geometry.pose_yaw_eye_suppress_deg,
                    )
                else:
                    ear_pose, eye_valid = ear_raw, True

                ear_val = ear_filter.update(ear_pose, ts) if use_smoothing else ear_pose
                mar_val = mar_filter.update(mar_raw, ts) if use_smoothing else mar_raw

                ear_th = profile_cur.ear_enter if profile_cur else cfg.thresholds_fallback.ear_enter
                perclos = perclos_tracker.update(ts, is_closed=(eye_valid and ear_val < ear_th), valid=eye_valid)
                gm = GeometryMetrics(
                    timestamp_monotonic=ts,
                    face_detected=True,
                    ear_left=ear_l,
                    ear_right=ear_r,
                    ear_raw=ear_raw,
                    ear_fused=ear_val,
                    eye_metrics_valid=eye_valid,
                    perclos=perclos,
                    mar_raw=mar_raw,
                    mar_smoothed=mar_val,
                    pitch_deg=pitch_val,
                    yaw_deg=yaw_val,
                    roll_deg=roll_raw,
                    pose_valid=True,
                )

            if not calibrator.is_ready:
                calibrator.update(gm)
            else:
                assert calibrator.profile is not None
                emitted_all.extend(fsm.update(gm, calibrator.profile))

    return emitted_all


def aggregate_clip_results(results: Sequence[ClipEvaluationResult]) -> Dict[str, Any]:
    tp = sum(r.tp for r in results)
    fn = sum(r.fn for r in results)
    fp = sum(r.fp for r in results)
    total_sec = sum(r.duration_sec for r in results)
    total_hours = max(1e-6, total_sec / 3600.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    fpr_per_hour = fp / total_hours

    all_lat = [lat for r in results for lat in r.latencies_sec]
    lat_p50 = float(np.percentile(all_lat, 50)) if all_lat else 0.0
    lat_p95 = float(np.percentile(all_lat, 95)) if all_lat else 0.0

    per_type_agg: Dict[str, Dict[str, Any]] = {}
    for et in EVALUATED_EVENT_TYPES:
        t_tp = sum(r.per_type[et]["tp"] for r in results)
        t_fn = sum(r.per_type[et]["fn"] for r in results)
        t_fp = sum(r.per_type[et]["fp"] for r in results)
        per_type_agg[et] = {
            "tp": t_tp,
            "fn": t_fn,
            "fp": t_fp,
            "recall": round(t_tp / (t_tp + t_fn), 4) if (t_tp + t_fn) > 0 else 0.0,
            "fpr_per_hour": round(t_fp / total_hours, 3),
        }

    return {
        "clips": len(results),
        "total_minutes": round(total_sec / 60.0, 2),
        "tp": tp,
        "fn": fn,
        "fp": fp,
        "event_recall": round(recall, 4),
        "precision": round(precision, 4),
        "fpr_per_hour": round(fpr_per_hour, 3),
        "latency_p50_sec": round(lat_p50, 3),
        "latency_p95_sec": round(lat_p95, 3),
        "per_event_type": per_type_agg,
    }
