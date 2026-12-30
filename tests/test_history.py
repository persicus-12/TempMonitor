import csv
import os
import tempfile
import unittest
from unittest.mock import patch
from tempmonitor.storage import history
from tempmonitor.storage.history import compute_health, history_stats

class HistoryTests(unittest.TestCase):
    def test_empty_history_stats(self):
        self.assertEqual(history_stats([]), (0, 0))

    def test_health_returns_collecting_for_short_history(self):
        rows = [(1_700_000_000, 50.0, 30.0, 60.0, 40.0)]
        result = compute_health(rows)
        self.assertEqual(result["cpu"]["status"], "collecting")
        self.assertEqual(result["gpu"]["status"], "collecting")

    def test_append_and_read_history_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "history.csv")
            with patch.object(history, "HISTORY_FILE", path):
                self.assertTrue(history.append_history(1000, 55, 30, None, 0))
                rows = history.read_history()
            self.assertEqual(rows, [(1000.0, 55.0, 30.0, None, 0.0)])

    def test_prune_history_replaces_file_with_recent_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "history.csv")
            now = 2_000_000_000
            old = now - (history.HISTORY_KEEP_DAYS + 2) * 86400
            with open(path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(["ts", "cpu_temp", "cpu_load", "gpu_temp", "gpu_load"])
                writer.writerow([old, 50, 30, 60, 40])
                writer.writerow([now - 60, 51, 31, 61, 41])
            with patch.object(history, "HISTORY_FILE", path):
                history.prune_history(now)
                rows = history.read_history()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0][0], float(now - 60))

    def test_clear_history_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "history.csv")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("header\n")
            with patch.object(history, "HISTORY_FILE", path):
                self.assertTrue(history.clear_history())
                self.assertTrue(history.clear_history())



    def test_summarize_history_supports_legacy_and_chart_rows(self):
        rows = [
            (1000.0, 40.0, 30.0, 50.0, 20.0),
            (1060.0, 60.0, 40.0, 70.0, 50.0),
        ]
        summary = history.summarize_history(rows)
        self.assertEqual(summary["samples"], 2)
        self.assertEqual(summary["cpu"]["maximum"], 60.0)
        self.assertEqual(summary["gpu"]["average"], 60.0)

        chart_rows = [(1000.0, 40.0, 50.0), (1060.0, 60.0, 70.0)]
        chart_summary = history.summarize_history(chart_rows)
        self.assertEqual(chart_summary["gpu"]["maximum"], 70.0)

    def test_downsample_history_preserves_time_order_and_missing_values(self):
        rows = [(float(i), float(i), None if i % 2 else float(i + 10))
                for i in range(100)]
        sampled = history.downsample_history(rows, max_points=10)
        self.assertLessEqual(len(sampled), 10)
        self.assertEqual(sampled, sorted(sampled, key=lambda row: row[0]))
        self.assertIsNotNone(sampled[0][1])

if __name__ == "__main__":
    unittest.main()
