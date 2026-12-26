"""Crash-safe offline JSONL event logger adhering to DA_1 Schema v1.0."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from dms.types import DMSEvent


class OfflineEventLogger:
    """Writes one JSON line per event locally without storing raw driver face video."""

    def __init__(self, output_dir: str | Path, session_id: str, enabled: bool = True) -> None:
        self.enabled = enabled
        self.output_dir = Path(output_dir)
        self.session_id = session_id
        self.log_path: Optional[Path] = None
        self._fh = None

        if self.enabled:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            self.log_path = self.output_dir / f"events_{session_id}.jsonl"
            self._fh = self.log_path.open("a", encoding="utf-8")

    def log_event(self, event: DMSEvent) -> None:
        if not self.enabled or self._fh is None:
            return
        payload = event.to_dict()
        self._fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self._fh.flush()

    def close(self) -> None:
        if self._fh is not None:
            self._fh.close()
            self._fh = None

    def __enter__(self) -> "OfflineEventLogger":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
