"""Safe CPU/chassis fan curve evaluation and hardware-control helpers.

GPU hardware/control sensors are intentionally excluded. GPU temperature may
be selected as a thermal input, but no GPU fan control is ever written.
"""
import math

MIN_SAFE_PERCENT = 30.0
_ALLOWED_CONTROL_HARDWARE = {"Motherboard", "SuperIO", "EmbeddedController"}
_GPU_MARKERS = ("gpu", "graphics", "vga", "video")
_FAN_MARKERS = ("fan", "pwm")


def is_safe_fan_control_target(hardware_type, hardware_name, sensor_name):
    """Allow only motherboard fan outputs; categorically reject GPU controls."""
    if str(hardware_type) not in _ALLOWED_CONTROL_HARDWARE:
        return False
    label = (str(hardware_name) + " " + str(sensor_name)).lower()
    if any(marker in label for marker in _GPU_MARKERS):
        return False
    # Be conservative: only expose controls explicitly identified as fan/PWM
    # outputs. Do not guess at pump, RGB, or generic motherboard controls.
    return any(marker in str(sensor_name).lower() for marker in _FAN_MARKERS)


def curve_percent(temperature, points):
    """Piecewise-linear interpolation over validated (temperature, percent) points."""
    value = float(temperature)
    if not math.isfinite(value):
        raise ValueError("temperature must be finite")
    if value <= points[0][0]:
        return float(points[0][1])
    for (t0, p0), (t1, p1) in zip(points, points[1:]):
        if value <= t1:
            ratio = (value - t0) / float(t1 - t0)
            return p0 + ratio * (p1 - p0)
    return float(points[-1][1])


def safe_percent(value, minimum=MIN_SAFE_PERCENT, maximum=100.0):
    """Clamp output to a conservative non-zero fan duty range."""
    return max(float(minimum), min(float(maximum), float(value)))
