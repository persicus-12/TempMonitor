# TempMonitor — CPU & Case Fan Curve

## Scope and GPU protection
- This feature writes only to explicitly named motherboard `Fan` / `PWM` control sensors exposed by LibreHardwareMonitor.
- GPU hardware types and controls whose names mention GPU, graphics, VGA or video are excluded from discovery and from the write path.
- GPU temperature may be selected as the curve's input. That reads a temperature sensor only; it does not change the GPU fan.
- Generic motherboard controls, pump controls and unknown outputs are not exposed.

## How to use
1. Open **Fan Curve** from the hamburger navigation.
2. Select the CPU fan and/or case fan PWM outputs that are clearly identified by the hardware library.
3. Choose CPU temperature, GPU temperature, or the maximum of CPU/GPU temperature as the input.
4. Set four temperature/speed points. Temperatures must increase; fan speeds must not decrease.
5. Turn on **Enable automatic fan curve** and click **Apply fan curve**.
6. Monitor temperatures and fan RPM after enabling. If the board exposes no supported controls, the editor remains unavailable and the BIOS curve continues to operate.

## Safety behavior
- Fan curve is disabled by default.
- Speeds are clamped to at least 30% and no more than the controller's supported maximum.
- If the chosen temperature input becomes unavailable, selected controls are returned to firmware default.
- Disabling the feature returns previously overridden controls to firmware default on the next hardware poll.
- The application restores firmware defaults during orderly shutdown.
- Failed writes trigger an attempt to restore firmware default control.
- Controls are applied on the existing hardware-monitor thread to avoid concurrent access to LibreHardwareMonitor's hardware tree.

## Hardware limitations
LibreHardwareMonitor exposes fan control only when the motherboard/controller and firmware provide a supported writable output. Some systems expose RPM sensors but no writable PWM control. Those fans cannot be controlled by this feature; use BIOS/UEFI or the PC manufacturer's utility instead.

This feature has not been validated against every motherboard, fan hub, or controller. Test conservatively and keep an eye on CPU/GPU temperatures and fan RPM after enabling. Do not select a control unless its hardware label clearly identifies the CPU or chassis fan you intend to control.
