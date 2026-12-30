# TempMonitor — Stage 3 performance optimization

Built on the Stage 2 updated project. The original upload and Stage 1/2 archives remain untouched.

## Changes

### Process collection
- Use `psutil.Process.oneshot()` while collecting multiple process properties to reduce repeated OS queries where supported.
- Replace full sorting for top CPU/RAM/disk lists with `heapq.nlargest`, keeping top-N selection proportional to the requested list size.
- Bound executable signature verification to 12 new/changed paths per sample.
- Reduce signature verification timeout from 30 seconds to 8 seconds.
- Bound signature metadata cache to 2,048 entries.
- Record process collection duration, process count and signature-cache size in each snapshot.
- Corrected use of `psutil.NotImplementedError` to Python's built-in `NotImplementedError`; the psutil module does not expose that exception attribute.

### GPU queries
- Cache process-level NVIDIA GPU query results for 3 seconds.
- Cache fallback NVIDIA temperature/fan queries for 5 seconds.

### UI updates
- Update process table rows in place rather than deleting and recreating every row.
- Preserve row identity, focus and selection where possible.
- Reorder existing rows to reflect current top-N ranking.
- Avoid rerendering process tables when the process snapshot timestamp has not changed.
- Keep search-triggered rendering responsive against the latest snapshot.

### Tests and measurement
- Added tests for bounded signature batches and cache size.
- Added tests for NVIDIA query caching.
- Added tests for top-N bounds.
- Added a regression test for platforms where process I/O counters raise `NotImplementedError`.
- Added `tests/performance_smoke.py` for measuring process collection on a target Windows machine.

## Validation

- Python compilation: passed.
- Unit tests: 26 passed.
- Tk UI smoke tests: passed at 100%, 125%, and 150% scaling (English dark and Persian light combinations).
- Floating widget smoke test: passed.
- Process collector benchmark in this Linux runner, 18 processes, 10 samples:
  - Stage 2 baseline median: 11.23 ms; max: 27.53 ms.
  - Stage 3 median: 4.35 ms; max: 12.96 ms.
  - Observed median reduction: approximately 61%.
  - Stage 2 baseline required a temporary benchmark-only compatibility shim for the existing `psutil.NotImplementedError` reference.
  - This is a small Linux-container comparison, not a Windows hardware benchmark and not a universal performance guarantee.

## Not validated

- Windows-specific CPU/RAM performance under real workloads.
- NVIDIA query timing on a machine with an NVIDIA driver and `nvidia-smi`.
- PowerShell signature verification latency on Windows.
- Long-running cache behavior on systems with very large process churn.
- Real hardware collection with LibreHardwareMonitor DLLs.

## Scope

No dashboard redesign or feature removal was performed. The changes focus on process collection efficiency, bounded expensive work, NVIDIA query caching, and reducing process-table UI churn.
