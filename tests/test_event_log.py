"""Testes do historico de eventos e da retencao de clipes."""
import csv
import os
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from camcontrol.event_log import EventLog


class EventLogTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.csv_path = self.root / "events.csv"
        self.rec_dir = self.root / "recordings"

    def tearDown(self):
        self._tmp.cleanup()

    def test_creates_csv_with_header(self):
        EventLog(self.csv_path, self.rec_dir)
        self.assertTrue(self.csv_path.exists())
        with self.csv_path.open(encoding="utf-8") as fh:
            self.assertEqual(next(csv.reader(fh)), ["timestamp", "camera", "clip"])

    def test_add_event_appends_row(self):
        log = EventLog(self.csv_path, self.rec_dir)
        log.add_event("Camera 1", "clipe.mp4")
        log.add_event("Camera 2")
        with self.csv_path.open(encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1][1:], ["Camera 1", "clipe.mp4"])
        self.assertEqual(rows[2][1:], ["Camera 2", ""])

    def test_cleanup_removes_only_old_files(self):
        log = EventLog(self.csv_path, self.rec_dir, retention_days=7)
        old = self.rec_dir / "velho.mp4"
        new = self.rec_dir / "novo.mp4"
        old.write_bytes(b"x")
        new.write_bytes(b"x")
        past = (datetime.now() - timedelta(days=10)).timestamp()
        os.utime(old, (past, past))

        removed = log.cleanup_old_recordings()

        self.assertEqual(removed, 1)
        self.assertFalse(old.exists())
        self.assertTrue(new.exists())

    def test_concurrent_writes_do_not_corrupt_csv(self):
        log = EventLog(self.csv_path, self.rec_dir)
        import threading

        threads = [
            threading.Thread(target=log.add_event, args=(f"Cam {i}", "")) for i in range(10)
        ]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        with self.csv_path.open(encoding="utf-8") as fh:
            rows = list(csv.reader(fh))
        self.assertEqual(len(rows), 11)  # header + 10 eventos


if __name__ == "__main__":
    unittest.main()
