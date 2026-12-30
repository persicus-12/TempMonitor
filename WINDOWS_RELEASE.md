# Stage 7 — Windows release build kit (TempMonitor 1.3.0)

This kit contains the complete Stage 6.3.2 application and Windows packaging
configuration. It is not a compiled Windows executable. Build on a Windows PC.

## Build the portable version

1. Extract the entire project into a writable folder.
2. Install **64-bit Python 3.12** from python.org, including the Python launcher.
3. Put your trusted LibreHardwareMonitorLib.dll and every companion DLL, configuration
   file, native subfolder and applicable redistribution notice into `dllfiles/`.
   Use compatible components from the same release; do not flatten subfolders.
4. Double-click `Build-TempMonitor.bat`. The first run downloads build dependencies
   into an isolated .build-env; an internet connection is needed for downloads.
5. The builder runs the test suite, packages the app, validates the Windows x64 PE
   header and checks that every supplied DLL-folder file is present and
   byte-identical in the package. On success it opens `release/`.

Share **release/TempMonitor-1.3.0-windows-x64-portable.zip** with users.
After extraction they launch TempMonitor/TempMonitor.exe. They must keep
the adjacent _internal folder; the executable by itself is not portable.
The Python interpreter, dependencies and your DLLs are packaged automatically.

## Build the optional installer

Install Inno Setup 6 (a current release supporting x64compatible architecture).
Double-click Build-Installer.bat. This runs the same build and compiles
**release/TempMonitor-Setup-1.3.0-x64.exe**, a single installation executable.
It installs into Program Files, creates a Start menu entry and optionally a
desktop shortcut, and registers an uninstaller. Settings and logs are retained
in the user's AppData. Disable start-with-Windows from inside the application
before uninstalling/moving the application; the uninstaller does not remove
scheduled startup tasks or user data automatically.

The builder itself does not need elevation. The application and installer
request administrator access. The installer does not launch the monitoring
application automatically. After installation, launch it via Start.

## Distribution and limitations

Target: Windows 10/11 x64, with a compatible .NET Framework installation
(the pythonnet Windows default is .NET Framework; use 4.7.2 or newer and
match your LibreHardwareMonitor build). Hardware and driver support varies.
ARM and 32-bit Windows are not validated; macOS/Linux are not supported.
Users do not need a separate Python installation or internet for normal use.
Running on someone else's PC requires their authorization to install/run
an elevated hardware-monitoring application. Portable means no installation,
not administrator-free or zero-local-data (AppData retains settings/history).

The elevated app uses a one-directory PyInstaller package rather than a
self-extracting one-file program. The built executable is unsigned unless
you arrange code signing; Windows SmartScreen or endpoint policy may warn
or prevent execution. Do not instruct users to disable security software.
For publication, review the redistribution licenses for the supplied DLLs
and all packaged dependencies; include required notices and license texts.
Use only trusted DLLs. Store the elevated app in a directory that untrusted
users cannot modify. Never run from an untrusted shared directory.

SHA256SUMS.txt lists integrity hashes, not a publisher signature.
For a public signed release, sign the application before packaging and sign
the final installer afterwards, then recompute checksums.

## Target-PC acceptance checklist (not run in the Linux preparation environment)

On a clean Windows x64 machine without Python installed:

- Verify the portable ZIP checksum; extract all files and launch TempMonitor.exe.
- Verify UAC behavior, system tray CPU/GPU icons, dashboard and sensor values.
- Test Settings, Customize, hamburger menu, both themes, live layout and accents.
- Confirm preferences survive exit/relaunch; inspect logs for startup errors.
- Test start-with-Windows, then disable it; verify exit stops monitoring.
- Repeat installation, shortcut launch, upgrade and uninstall using Setup EXE.
- Confirm user data remains after uninstall and no startup task was left enabled.
- Test a missing/incompatible hardware dependency in a disposable copy;
  an error dialog and diagnostic log should be available on startup failure.

Build tests validate package structure and payload integrity but not Windows
execution, DLL dependency compatibility, installer compilation, sensor access,
or clean-PC runtime behavior. The DLLs have not been supplied in this source kit.
