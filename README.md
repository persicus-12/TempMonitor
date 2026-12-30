# TempMonitor 1.3.0 — Stage 7 — Windows distribution kit

See [Stage 6.3.2 Menu Actions](STAGE6_3_2_MENU_ACTIONS.md) for the latest navigation update.

See [Stage 6.3.1 Live Customization](STAGE6_3_1_LIVE_CUSTOMIZATION.md) for the latest fixes.

See [Stage 6.2 Premium Dashboard](STAGE6_2_PREMIUM_DASHBOARD.md) for changes, validation and the Windows GUI checklist.

## Windows release

See [Windows Release Build Guide](WINDOWS_RELEASE.md) for portable EXE and installer builds.

## Run

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 main.py
```

For a windowed launch, run `TempMonitor.pyw`. Place `LibreHardwareMonitorLib.dll` and all of its required companion DLL files in the dedicated `dllfiles/` folder at the project root. Source launches check `dllfiles/` first, then development fallback locations. Packaged releases use the bundled `_internal/dllfiles/` directory. It also registers the selected folder for Windows native DLL dependency loading.

## Structure

- `tempmonitor/app.py`: application lifecycle and background loop
- `tempmonitor/config/`: defaults, config persistence and translation catalog
- `tempmonitor/hardware/`: hardware initialization and sensor collection
- `tempmonitor/monitoring/`: alert/tracker logic and tooltip composition
- `tempmonitor/storage/`: CSV history and cooling-health calculations
- `tempmonitor/ui/`: Tkinter themes, widgets, settings and live monitor windows
- `tempmonitor/localization/`: translation lookup and Persian RTL shaping
- `tempmonitor/presentation.py`: tray icon rendering
- `tempmonitor/tray.py`: tray menu integration
- `tempmonitor/shared.py`: shared thread-safe state containers
- `tempmonitor/utils/`: Windows startup integration

Application data remains in `%APPDATA%\TempMonitor`.

## Tests

Run the platform-independent unit tests with:

```powershell
py -3.12 -m unittest discover -s tests -v
```

The live hardware collector and tray integration require Windows and the LibreHardwareMonitor DLLs, so those are validated on the target Windows machine.
