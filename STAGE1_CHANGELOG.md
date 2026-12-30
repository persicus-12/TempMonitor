# TempMonitor — Stage 1 stabilization changes

This is a working-copy update based on the uploaded `tempmonitorv2.zip`. The original upload was not modified.

## Changes

- Added centralized configuration normalization and range/type validation for language, theme, temperature unit, monitoring interval, alert thresholds, widget options, tooltip flags, fan names, geometry, and custom sensor categories.
- Made configuration saves atomic using a temporary file, `fsync`, and `os.replace`.
- Preserved nested configuration dictionary identities during saves so live UI components retain valid references.
- Added safe runtime fallback for malformed monitoring intervals.
- Retained background worker references and added bounded shutdown joins.
- Prevented closing the hardware collector while the hardware-monitor worker is still alive.
- Replaced overwrite-only error logging with timestamped rotating logs (1 MB per file, three backups).
- Improved history persistence diagnostics, atomic pruning, and idempotent clearing.
- Added regression tests for invalid configuration, configuration persistence, history round-trips, pruning, and clearing.

## Validation performed

- Python source compilation and AST parsing.
- Unit tests: 15 passed.
- Tk UI smoke test at 1.0x, 1.25x, and 1.5x scaling.
- Floating-widget interaction smoke test passed.

## Not validated in this environment

- Actual Windows hardware collection, because the archive does not include the LibreHardwareMonitor DLL.
- Windows tray integration, UAC, scheduled-task autostart, notifications, and packaged executable behavior.
- Long-duration resource usage and hardware-specific worker shutdown under real device/driver faults.

## Scope

Only Stage 1 stabilization work was implemented. Hardware-vendor support, major UI redesign, performance redesign, and new features remain for later approved stages.
