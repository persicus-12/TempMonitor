"""Run a lightweight process-monitor benchmark on the target Windows PC.

Usage from the project directory:
    python tests/performance_smoke.py --samples 15

This reports observations only; it does not assert universal performance targets.
"""
import argparse
import statistics
import time

from tempmonitor.hardware.process_collector import ProcessCollector


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=15)
    args = parser.parse_args()
    collector = ProcessCollector()
    durations = []

    for index in range(max(3, args.samples)):
        started = time.perf_counter()
        snapshot = collector.collect()
        elapsed_ms = (time.perf_counter() - started) * 1000
        durations.append(elapsed_ms)
        print(
            f"sample={index + 1:02d} "
            f"processes={snapshot['process_count']} "
            f"duration_ms={elapsed_ms:.2f} "
            f"signature_cache={snapshot['collection_stats']['signature_cache_entries']}"
        )
        time.sleep(0.25)

    ordered = sorted(durations)
    p95_index = min(len(ordered) - 1, int(len(ordered) * 0.95))
    print("\nSummary")
    print(f"samples: {len(durations)}")
    print(f"median_ms: {statistics.median(durations):.2f}")
    print(f"p95_ms: {ordered[p95_index]:.2f}")
    print(f"max_ms: {max(durations):.2f}")
    print(f"mean_ms: {statistics.mean(durations):.2f}")


if __name__ == "__main__":
    main()
