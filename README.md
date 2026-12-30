# TempMonitor

**A Windows PC hardware and system monitoring application built with Python.**

TempMonitor is a desktop application for monitoring hardware sensors, system resource usage, temperatures, and running processes through a unified graphical interface.

Built with Python, Tkinter, LibreHardwareMonitor, and psutil, TempMonitor combines hardware monitoring with process-level resource tracking. Its customizable dashboard and CPU/case fan curve editor are designed to make everyday PC monitoring easier.

> **Project status:** Stage 7.1 source package. Features and compatibility depend on the hardware, firmware, drivers, and monitoring interfaces available on the system.

## Features

### Hardware monitoring
- CPU and GPU temperatures and available sensor readings.
- Motherboard sensors, fan speeds, clocks, voltages, and other readings where exposed by the hardware.
- Current, minimum, and maximum values where supported.
- Hardware sensor exploration and temperature/health monitoring.

Hardware readings are provided through the integrated LibreHardwareMonitor library. Sensor availability and accuracy depend on the hardware, firmware, drivers, and supported interfaces.

### System resource monitoring
- CPU utilization and RAM usage.
- Disk activity and I/O.
- System-wide network activity.
- GPU information when supported.
- Performance history and activity visualizations.

### Process monitor
- Top CPU-consuming processes.
- Top RAM-consuming processes.
- Top disk-I/O processes.
- Process names, PIDs, executable paths, details, and resource information.
- Access to process details from the monitoring interface.

### Process security awareness
TempMonitor includes a basic, heuristic process assessment that can consider executable location, digital-signature status, publisher information, unexpected paths, and possible system-process name impersonation.

Assessments are presented as **Normal**, **Unverified**, or **Suspicious** according to the indicators available to the application.

This is an awareness aid—not an antivirus or malware-detection engine. An unsigned application or an executable in a user directory is not automatically malicious. TempMonitor does not automatically terminate or delete processes.

### Sensor explorer
Explore detected hardware sensors and inspect individual readings.

### Fan curve editor
Configure automatic cooling curves using CPU and/or GPU temperature readings as inputs.

The Stage 7.1 fan-control design includes:
- Adjustable temperature/fan-speed curve points.
- An enable/disable control.
- Discovery and eligibility checks for supported motherboard fan/PWM outputs.
- Restoration of firmware/BIOS fan control when automatic control is disabled or cannot safely be applied.

**GPU fan protection:** TempMonitor's fan-curve feature is intended for compatible CPU and PC case fan outputs. GPU temperature may be used as a control input, but TempMonitor must not write GPU fan speed. Unsupported or unverified controllers should remain under firmware/BIOS control. Fan control is hardware-dependent; verify fan RPM and temperatures after configuration.

### Customizable dashboard and interface
- Dark and light themes.
- Custom accent colors and dashboard card sizing.
- Compact and expanded dashboard modes.
- Show/hide dashboard panels.
- Floating monitoring widget.
- Hamburger navigation and responsive layouts.
- Persistent dashboard preferences.

### Background monitoring
Background workers separate hardware collection from process collection to help keep the interface responsive and handle individual collection errors without unnecessarily stopping the application.

## Technology

| Technology | Purpose |
|---|---|
| Python 3.12 | Application runtime |
| Tkinter | Desktop interface |
| LibreHardwareMonitor | Hardware sensor monitoring |
| pythonnet | .NET library integration |
| psutil | Process and system resource monitoring |
| PyInstaller | Windows application packaging |
| Inno Setup | Optional Windows installer creation |

## Requirements

For running from source:
- Windows 10 or Windows 11, 64-bit.
- Python 3.12, 64-bit.
- Dependencies listed in `requirements.txt`.
- Required hardware-monitoring DLLs and companion files in `dllfiles/` for the supported hardware integration.

Hardware readings and fan-control support vary by system. Administrator permissions may be required for some hardware interfaces.

## Installation and usage

### Run from source

1. Install 64-bit Python 3.12.
2. Open PowerShell in the repository directory.
3. Install dependencies:

   ```powershell
   py -3.12 -m pip install -r requirements.txt
   ```

4. Ensure the required LibreHardwareMonitor DLL and companion files are present in `dllfiles/`.
5. Start the application:

   ```powershell
   py -3.12 main.py
   ```

### Windows release packages

When official release packages are published, download them from the repository's **Releases** page:

[GitHub Releases](https://github.com/persicus-12/TempMonitor/releases)

The project is configured for portable and installer-style Windows packaging. Do not assume a release package is available until one has actually been published.

## Hardware compatibility

- Hardware sensors are exposed only when supported by the device, firmware, driver, and monitoring library.
- Fan control is limited to compatible, explicitly identified motherboard fan/PWM outputs.
- Unsupported controllers must be handled safely and left under firmware/BIOS control.
- GPU temperature may be used as a curve input; GPU fan speed is not controlled by this feature.

## Fan curve safety

1. Fan control is disabled by default.
2. Only supported CPU and case fan outputs are eligible.
3. GPU fan outputs must never be selected or written to.
4. Disabling the feature must restore motherboard firmware/BIOS fan control.
5. If a controller's capabilities cannot be confirmed, do not attempt to control it.
6. After changing a curve, verify actual fan RPM and system temperatures under load.

See [FAN_CURVE_GUIDE.md](FAN_CURVE_GUIDE.md) for additional guidance.

## Build a Windows executable

Builds should be performed on Windows using 64-bit Python 3.12.

1. Install the build dependencies:

   ```powershell
   py -3.12 -m pip install -r requirements-build.txt
   ```

2. Check that the required DLLs and companion files are present in `dllfiles/`.
3. Build the portable application:

   ```powershell
   .\Build-TempMonitor.bat
   ```

4. To build the installer, install Inno Setup 6 and run:

   ```powershell
   .\Build-Installer.bat
   ```

The PyInstaller configuration is in `TempMonitor.spec`; installer configuration is in `TempMonitor.iss`. A successful build on another machine is not guaranteed until tested on that Windows environment.

## Testing

Run the automated test suite from the repository root:

```powershell
py -3.12 -m compileall -q tempmonitor tests
py -3.12 -m unittest discover -s tests -v
```

Hardware-specific behavior and Windows packaging should also be validated on the target hardware and a clean Windows system.

## Screenshots

Screenshots will be added here when approved application screenshots are available.

<!-- Suggested: add images under docs/screenshots/ and link them here. -->

## Development status

This repository contains the **TempMonitor Stage 7.1** source package. The included automated tests cover application logic and selected hardware/fan-curve safety behaviors. They do not replace real-world testing across different motherboards, fan controllers, GPUs, and Windows installations.

Future improvements should be documented as planned until implemented and tested. Avoid describing planned functionality as currently available.

## Disclaimer

TempMonitor is a system-monitoring and process-awareness application. It is not a replacement for antivirus software or a dedicated endpoint-security product. Process assessments are heuristic and are not definitive malware detections.

Hardware sensor availability and accuracy depend on the underlying system. Fan control is hardware-dependent. Always verify fan RPM and system temperatures after configuring custom cooling profiles.

**GPU fan speed is not controlled by the TempMonitor fan-curve feature.**

## License
Original project created by persicus-12.

Original repository:
https://github.com/persicus-12/TempMonitor

If you use, modify, or redistribute this project, please preserve this attribution notice and acknowledge the original TempMonitor project.

Modified versions should clearly identify their modifications and must not imply that they are the original project.
---

**TempMonitor — Monitor smarter. Understand better. Cool better.**
