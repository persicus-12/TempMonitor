# TempMonitor — Stage 2 hardware reliability changes

Built on the Stage 1 updated project. The original upload and Stage 1 archive remain untouched.

## Changes

- Isolated LibreHardwareMonitor device update failures so a failing device does not stop healthy devices from being sampled.
- Isolated sensor and sub-hardware enumeration failures and recorded concise diagnostics (device, stage, exception type).
- Marked sensor values unavailable when the owning hardware update fails, rather than presenting potentially stale cached values as current.
- Added per-device availability status and aggregate hardware status counts.
- Added a serializable hardware diagnostics report, including detected GPU vendors and available/unavailable GPU sensor metrics.
- Corrected NVIDIA throttle parsing so `N/A` and other unrecognized responses remain unknown rather than being reported as inactive.
- Preserved the existing boolean `gpu_thr` field for UI compatibility while adding `gpu_thr_status` (`active`, `inactive`, or `unknown`).
- Added automated tests for GPU vendor identification, capability summaries, failed-device isolation, failed-parent/healthy-child collection, and NVIDIA throttle tri-state behavior.

## Validation

- 20 unit tests passed.
- All 38 Python source files compiled successfully.

## Limitations

- AMD and Intel GPU temperature/load/power/fan readings are collected through LibreHardwareMonitor when exposed by the driver and library.
- GPU throttling status remains NVIDIA-specific because the current project has no validated vendor-independent throttle signal. AMD/Intel throttling is reported as unknown, not as inactive.
- Real Windows hardware validation is still required. The supplied archive does not include `LibreHardwareMonitorLib.dll` and its companion runtime files.
- This stage adds structured diagnostics to each hardware snapshot; a dedicated user-facing diagnostics screen is a separate UI task.
