#!/usr/bin/env python3
"""Validate DA_1 dataset manifest for zero subject/session data leakage and valid annotations."""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from dms.evaluation import VALID_ANNOTATION_TYPES  # noqa: E402

REQUIRED_COLUMNS = (
    "clip_id",
    "subject_id",
    "session_id",
    "split",
    "lighting",
    "glasses",
    "duration_sec",
    "fps",
    "source_relpath",
    "annotation_relpath",
)


def validate_manifest(manifest_path: Path, data_root: Optional[Path] = None) -> Tuple[bool, List[str], Dict[str, int]]:
    """Return (is_valid, errors, split_counts)."""
    errors: List[str] = []
    split_counts: Dict[str, int] = defaultdict(int)
    if not manifest_path.exists():
        return False, [f"Manifest not found: {manifest_path}"], {}

    base_dir = data_root or (manifest_path.parent.parent)
    subject_splits: Dict[str, Set[str]] = defaultdict(set)
    session_splits: Dict[str, Set[str]] = defaultdict(set)
    seen_clips: Set[str] = set()

    with manifest_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            return False, ["Manifest CSV has no header row."], {}
        missing_cols = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing_cols:
            return False, [f"Missing required manifest columns: {missing_cols}"], {}

        for row_num, row in enumerate(reader, start=2):
            clip_id = row["clip_id"].strip()
            subject_id = row["subject_id"].strip()
            session_id = row["session_id"].strip()
            split = row["split"].strip().lower()

            if clip_id in seen_clips:
                errors.append(f"Row {row_num}: duplicate clip_id '{clip_id}'")
            seen_clips.add(clip_id)

            if split not in {"train", "val", "test"}:
                errors.append(f"Row {row_num}: invalid split '{split}' (must be train/val/test)")
            split_counts[split] += 1

            subject_splits[subject_id].add(split)
            session_splits[session_id].add(split)

            try:
                duration_sec = float(row["duration_sec"])
                fps = float(row["fps"])
                if duration_sec <= 0 or fps <= 0:
                    errors.append(f"Row {row_num} ({clip_id}): duration_sec and fps must be > 0")
            except ValueError:
                errors.append(f"Row {row_num} ({clip_id}): non-numeric duration_sec or fps")
                duration_sec = 0.0

            src_path = base_dir / row["source_relpath"].strip()
            ann_path = base_dir / row["annotation_relpath"].strip()
            if not src_path.exists():
                errors.append(f"Row {row_num} ({clip_id}): missing source file {src_path}")
            if not ann_path.exists():
                errors.append(f"Row {row_num} ({clip_id}): missing annotation file {ann_path}")
            else:
                errors.extend(_validate_annotation_file(ann_path, clip_id, duration_sec))

    # Strict subject-disjoint & session-disjoint checks
    for subj, splits in sorted(subject_splits.items()):
        if len(splits) > 1:
            errors.append(f"DATA LEAKAGE: subject_id '{subj}' appears in multiple splits: {sorted(splits)}")

    for sess, splits in sorted(session_splits.items()):
        if len(splits) > 1:
            errors.append(f"DATA LEAKAGE: session_id '{sess}' appears in multiple splits: {sorted(splits)}")

    return len(errors) == 0, errors, dict(split_counts)


def _validate_annotation_file(ann_path: Path, clip_id: str, duration_sec: float) -> List[str]:
    errs: List[str] = []
    with ann_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        req = ("event_id", "event_type", "start_sec", "end_sec")
        if reader.fieldnames is None or any(c not in reader.fieldnames for c in req):
            return [f"{clip_id}: annotation {ann_path.name} missing columns {req}"]
        for idx, row in enumerate(reader, start=2):
            et = row["event_type"].strip()
            if et not in VALID_ANNOTATION_TYPES:
                errs.append(f"{clip_id} ({ann_path.name}:{idx}): unknown event_type '{et}'")
            try:
                s = float(row["start_sec"])
                e = float(row["end_sec"])
                if s < 0 or e <= s or (duration_sec > 0 and e > duration_sec + 1.0):
                    errs.append(f"{clip_id} ({ann_path.name}:{idx}): invalid interval [{s}, {e}] for duration {duration_sec}")
            except ValueError:
                errs.append(f"{clip_id} ({ann_path.name}:{idx}): non-numeric start_sec/end_sec")
    return errs


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate DA_1 dataset manifest for subject-disjoint splits.")
    parser.add_argument("--manifest", default="data/metadata/manifest_synthetic.csv")
    args = parser.parse_args()

    mpath = Path(args.manifest)
    if not mpath.is_absolute():
        mpath = REPO_ROOT / mpath

    ok, errors, counts = validate_manifest(mpath)
    if not ok:
        print(f"MANIFEST_INVALID ({len(errors)} error(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print(f"MANIFEST_OK | path={mpath.relative_to(REPO_ROOT)} | splits={counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
