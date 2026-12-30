import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tempmonitor.hardware.process_collector import ProcessCollector


class ProcessCollectorPerformanceTests(unittest.TestCase):
    def test_signature_verification_is_batched(self):
        collector = ProcessCollector(max_signature_batch=2)
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for index in range(5):
                path = os.path.join(directory, f"app-{index}.exe")
                with open(path, "wb") as handle:
                    handle.write(b"sample")
                paths.append(path)

            calls = []

            def fake_run(args, **kwargs):
                batch = json.loads(kwargs["input"])
                calls.append(batch)
                result = [
                    {"path": item, "status": "Valid", "publisher": "Test"}
                    for item in batch
                ]
                return SimpleNamespace(stdout=json.dumps(result))

            with patch("tempmonitor.hardware.process_collector.subprocess.run",
                       side_effect=fake_run):
                collector._collect_signatures(paths)
                collector._collect_signatures(paths)
                collector._collect_signatures(paths)

            self.assertEqual([len(batch) for batch in calls], [2, 2, 1])
            self.assertLessEqual(max(map(len, calls)), 2)
            self.assertEqual(len(collector._signature_cache), 5)

    def test_signature_cache_has_a_hard_memory_bound(self):
        collector = ProcessCollector(signature_cache_limit=32)
        for index in range(50):
            collector._cache_signature(
                f"path-{index}",
                {"fingerprint": (1, 1), "status": "Valid", "publisher": None},
            )
        self.assertEqual(len(collector._signature_cache), 32)
        self.assertNotIn("path-0", collector._signature_cache)
        self.assertIn("path-49", collector._signature_cache)

    def test_gpu_queries_are_cached_for_configured_interval(self):
        collector = ProcessCollector(gpu_cache_ttl=3)
        responses = iter([
            "25, 100, 8000",
            "123, 40",
        ])
        with patch("tempmonitor.hardware.process_collector.time.monotonic",
                   side_effect=[10.0, 11.0, 12.0]), \
             patch.object(collector, "_run_nvidia_smi",
                          side_effect=lambda *args: next(responses)) as run:
            first = collector._collect_gpu()
            second = collector._collect_gpu()
            self.assertTrue(first["available"])
            self.assertEqual(first["utilization"], 25.0)
            self.assertEqual(second["memory_used_mb"], 100.0)
            self.assertEqual(run.call_count, 2)

    def test_top_n_is_bounded(self):
        collector = ProcessCollector(top_n=3)
        self.assertEqual(collector.top_n, 3)

    def test_collection_tolerates_unsupported_process_io_counters(self):
        class FakeProcess:
            pid = 123

            def oneshot(self):
                from contextlib import nullcontext
                return nullcontext()

            def name(self):
                return "sample.exe"

            def create_time(self):
                return 1.0

            def exe(self):
                return None

            def cpu_times(self):
                return SimpleNamespace(user=1.0, system=0.5)

            def memory_info(self):
                return SimpleNamespace(rss=1024 * 1024)

            def io_counters(self):
                raise NotImplementedError("I/O counters unsupported")

        collector = ProcessCollector()
        from contextlib import ExitStack
        with ExitStack() as stack:
            stack.enter_context(patch(
                "tempmonitor.hardware.process_collector.psutil.virtual_memory",
                return_value=SimpleNamespace(total=8 * 1024 ** 3),
            ))
            stack.enter_context(patch(
                "tempmonitor.hardware.process_collector.psutil.process_iter",
                return_value=[FakeProcess()],
            ))
            stack.enter_context(patch.object(collector, "_collect_signatures"))
            stack.enter_context(patch.object(
                collector, "_collect_gpu",
                return_value={"available": False, "processes": {}},
            ))
            stack.enter_context(patch.object(
                collector, "_collect_network",
                return_value={"download_bytes_sec": None, "upload_bytes_sec": None},
            ))
            snapshot = collector.collect()

        self.assertEqual(snapshot["process_count"], 1)
        self.assertIsNone(snapshot["processes"][0]["read_bytes_sec"])
        self.assertIsNone(snapshot["processes"][0]["write_bytes_sec"])


if __name__ == "__main__":
    unittest.main()
