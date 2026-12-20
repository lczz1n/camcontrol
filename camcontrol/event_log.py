"""Historico de eventos em CSV e limpeza de gravacoes antigas (com lock)."""
from __future__ import annotations

import csv
import threading
from datetime import datetime, timedelta
from pathlib import Path


class EventLog:
    """Escrita centralizada e segura em `events.csv` + retencao de clipes."""

    def __init__(self, csv_path: str | Path, recordings_dir: str | Path, retention_days: int = 7):
        self.csv_path = Path(csv_path)
        self.recordings_dir = Path(recordings_dir)
        self.retention_days = retention_days
        self._lock = threading.Lock()
        self.recordings_dir.mkdir(parents=True, exist_ok=True)
        if not self.csv_path.exists():
            with self._lock, self.csv_path.open("w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow(["timestamp", "camera", "clip"])

    def add_event(self, camera: str, clip: str = "") -> list[str]:
        row = [datetime.now().isoformat(timespec="seconds"), camera, clip]
        with self._lock, self.csv_path.open("a", newline="", encoding="utf-8") as fh:
            csv.writer(fh).writerow(row)
        return row

    def cleanup_old_recordings(self, now: datetime | None = None) -> int:
        cutoff = (now or datetime.now()) - timedelta(days=self.retention_days)
        removed = 0
        for path in self.recordings_dir.glob("*"):
            if not path.is_file():
                continue
            if datetime.fromtimestamp(path.stat().st_mtime) < cutoff:
                path.unlink(missing_ok=True)
                removed += 1
        return removed
