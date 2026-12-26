"""Unit & regression tests for Phase 4 manifest leakage checks, event matching & ablation superiority."""

import csv
import sys
from pathlib import Path

from dms.evaluation import GroundTruthEvent, match_events_to_ground_truth
from dms.types import DMSEvent

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from validate_manifest import validate_manifest  # noqa: E402


def _ev(ts: float, etype: str) -> DMSEvent:
    return DMSEvent(
        session_id="s",
        timestamp_iso="2026-12-26T00:00:00+07:00",
        monotonic_sec=ts,
        event_type=etype,
        severity="HIGH",
        duration_sec=1.6,
        metrics={},
        calibration_mode="auto",
    )


def test_event_matching_tp_fn_fp_and_latency() -> None:
    gt = [
        GroundTruthEvent("1", "DROWSY_EYE", 10.0, 12.5),
        GroundTruthEvent("2", "YAWN", 30.0, 33.0),
    ]
    preds = [
        _ev(11.6, "DROWSY_EYE"),  # TP (latency 1.6s)
        _ev(50.0, "YAWN"),        # FP #1
        _ev(51.0, "YAWN"),        # Merged into FP #1 (within 3.0s window)
        _ev(65.0, "YAWN"),        # FP #2
    ]
    tp, fn, fp, latencies, per_type = match_events_to_ground_truth(preds, gt, tolerance_sec=1.5, fp_merge_window_sec=3.0)
    assert tp == 1
    assert fn == 1
    assert fp == 2
    assert len(latencies) == 1 and abs(latencies[0] - 1.6) < 1e-6
    assert per_type["DROWSY_EYE"]["tp"] == 1
    assert per_type["YAWN"]["fn"] == 1 and per_type["YAWN"]["fp"] == 2


def test_manifest_validator_catches_subject_leakage(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    (data_dir / "metadata").mkdir(parents=True)
    (data_dir / "annotations").mkdir(parents=True)
    (data_dir / "processed").mkdir(parents=True)

    for cid in ("C1", "C2"):
        (data_dir / "processed" / f"{cid}.csv").write_text("timestamp_monotonic\n0.0\n", encoding="utf-8")
        (data_dir / "annotations" / f"{cid}.csv").write_text(
            "event_id,event_type,start_sec,end_sec,notes\n1,DROWSY_EYE,10.0,12.5,ok\n", encoding="utf-8"
        )

    manifest = data_dir / "metadata" / "manifest.csv"
    with manifest.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["clip_id", "subject_id", "session_id", "split", "lighting", "glasses", "duration_sec", "fps", "source_relpath", "annotation_relpath"])
        # Same subject S01 illegally placed in both val and test!
        w.writerow(["C1", "S01", "sess1", "val", "day", "none", "60.0", "30.0", "processed/C1.csv", "annotations/C1.csv"])
        w.writerow(["C2", "S01", "sess2", "test", "day", "none", "60.0", "30.0", "processed/C2.csv", "annotations/C2.csv"])

    ok, errors, _ = validate_manifest(manifest, data_root=data_dir)
    assert ok is False
    assert any("DATA LEAKAGE" in e and "S01" in e for e in errors)


def test_ablation_proposed_outperforms_baselines_when_synthetic_present() -> None:
    """Regression check: proposed_adaptive must beat frame-count on Recall and fixed on FPR/h."""
    ablation_json = REPO_ROOT / "benchmarks" / "results" / "ablation_summary.json"
    if not ablation_json.exists():
        return
    import json

    summary = json.loads(ablation_json.read_text(encoding="utf-8"))
    base = summary["modes"]["baseline_frame_count"]["overall"]
    fixed = summary["modes"]["fixed_monotonic"]["overall"]
    prop = summary["modes"]["proposed_adaptive"]["overall"]

    assert prop["event_recall"] >= 0.90
    assert prop["event_recall"] > base["event_recall"]
    assert prop["fpr_per_hour"] <= 1.0
    assert prop["fpr_per_hour"] < fixed["fpr_per_hour"]

