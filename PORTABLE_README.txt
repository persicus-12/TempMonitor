TempMonitor 1.3.0 | Windows x64

1. Extract the entire portable ZIP into its own folder.
2. Launch TempMonitor.exe from that folder; keep _internal beside it.
3. Approve the Windows administrator prompt for hardware monitoring.
4. Open the dashboard using TempMonitor's CPU/GPU notification area icons
   (you may need to expand the hidden tray icons).

No separate Python installation is needed.
Requires a supported Windows x64 PC, compatible .NET Framework and
LibreHardwareMonitor-supported hardware. Some sensors can be unavailable.
Do not place untrusted files in the application folder: it runs elevated.

Settings and history are kept in %APPDATA%\TempMonitor, not in this folder.
Exit TempMonitor and disable its start-with-Windows option before moving,
deleting or uninstalling it. On a new location, re-enable startup if desired.
Startup errors are recorded in %APPDATA%\TempMonitor\temp_tray_error.log.
This build is unsigned unless the distributor signs it.
