# TempMonitor Stage 6.2 — Premium Dashboard

Built directly from Stage 6.1 (premium hamburger navigation). Stage 6.1 is preserved as a separate archive. This is a source-project release, not a compiled Windows executable.

## Design and interaction
- A simplified top header with TempMonitor branding, localized section titles and a real telemetry status badge.
- A system identity card with the local computer name, uptime and the last published sample time. The hostname is displayed locally; no network request is made.
- Larger 116 logical-pixel CPU, GPU and memory gauges. Device model names now occupy the full card width instead of sharing the cramped gauge column. Temperature, usage and hardware-specific secondary metrics remain visible.
- Resource cards highlight the fullest mounted drive, fastest reported fan and live upload/download rates. Existing capacity bars, fan animation, storage details and temperature history remain.
- The network panel displays the most active reporting adapter, separate upload/download values and an in-memory history of up to 60 published samples for the selected adapter. It resets when the displayed adapter changes and does not connect through unavailable readings.
- Dark theme: graphite/navy surfaces, cool blue controls, cyan CPU, mint GPU, lavender memory. Light theme: off-white/slate surfaces, deeper blue controls and darker semantic colors.
- Shared palette applied to the floating widget, Settings, Sensor Explorer, Process Monitor and common table/selection styles. Selected text foreground now contrasts with both theme accents.
- Hamburger navigation retains its overlay placement; focus returns to the menu after closing, and the drawer animation follows resize changes. Escape, Ctrl+M and Ctrl+1–5 remain.
- Chart range controls have their own row to avoid crowding the temperature legend at narrow widths.

## Telemetry and reliability
- Header and Overview distinguish initial waiting, delayed values, detected throttling, high/warm temperatures, high memory use, partial readings and recent telemetry.
- A publication is considered delayed after the greater of 8 seconds or 3 configured collection intervals; this is a UI heuristic, not a new hardware health algorithm.
- Temperature statuses reflect existing warm/hot color thresholds; high memory use reflects the existing RAM alert limit. No notifications, thresholds, or health-score algorithms were changed.
- Network collector keeps absent rates as None rather than falsely reporting zero. A real measured zero is retained. The selection helper tolerates missing/invalid rates without crashing.
- Stale data remains visible with an explicit delayed status; cooling animation stops on stale readings.
- One cooling-history calculation feeds both health score views per refresh. Identical progress-bar values no longer repaint the bar. No additional polling thread or dependency.
- Cancel pending refresh, geometry, drawer, fan and gauge animations when the monitor window is destroyed (also when settings rebuild it).

## Files
- New: `tempmonitor/ui/dashboard.py`, `tempmonitor/ui/network_chart.py`.
- Updated: `windows.py`, `design_system.py`, `gauges.py`, `widget.py`, `sensor_explorer.py`, `process_monitor.py` under `tempmonitor/ui/`; `tempmonitor/hardware/collector.py`.
- New tests: `tests/test_dashboard.py`, `tests/test_dashboard_visuals.py`; expanded collector and GUI smoke coverage.
- No config key, data directory, history schema, tray command, Windows startup method or dependency requirement was intentionally changed.

## Validation
- Python compilation: passed.
- Unit regression suite: 41 passed (28 original tests plus 13 new checks). Includes network missing/zero, adapter switching, data freshness, threshold behavior, semantic contrast, chart drawing commands, and actual Pillow floating-widget image generation in both themes.
- Full desktop GUI smoke (100% English/dark, 125% Persian/light, 150% English/dark) and widget interaction smoke: attempted but blocked at Tk startup because the build environment has no usable display server. These scripts are included; do not treat them as passed.
- Real Windows hardware, tray, high-DPI and driver integration were not tested in this environment.

## Target-PC verification
Install the existing dependencies and place the LibreHardwareMonitor DLL and companion files in `dllfiles/` as described in README.md. From the project root on Windows PowerShell:
```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 -m unittest discover -s tests -v
$env:PYTHONPATH = "."
py -3.12 tests/ui_smoke.py 1.0 en dark
py -3.12 tests/ui_smoke.py 1.25 fa light
py -3.12 tests/ui_smoke.py 1.5 en dark
py -3.12 tests/widget_smoke.py
py -3.12 main.py
```
The 150% smoke test requires a 1920 × 1080 or larger display as specified in its script.

Check drawer click, backdrop, Escape, keyboard focus, selection and resizing; test light/dark and English/Persian layout on the target display; verify CPU/GPU names, unavailable sensors, or zero speeds; generate normal network activity and inspect graph and units; verify Process/Sensor/Settings/Health screens and CSV export; close/reopen and switch themes while animations run. Network history is session-only and limited to the currently displayed adapter; it is not exported to the existing temperature analytics CSV.

Tkinter surfaces use crisp borders and simulated gloss. Native Windows blur, hardware-accelerated animations and a compiled installer are not part of this milestone.
