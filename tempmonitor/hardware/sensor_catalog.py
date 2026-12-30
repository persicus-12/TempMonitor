


"""Normalize LibreHardwareMonitor sensors for the Sensor Explorer."""
import math


_CATEGORY_BY_HARDWARE = {
    "Cpu": "cpu",
    "Motherboard": "motherboard",
    "SuperIO": "motherboard",
    "EmbeddedController": "motherboard",
    "Storage": "storage",
    "Network": "network",
    "Battery": "battery",
    "Memory": "ram",
}

_UNIT_BY_TYPE = {
    "Temperature": "°C",
    "Fan": "RPM",
    "Clock": "MHz",
    "Frequency": "MHz",
    "Voltage": "V",
    "Power": "W",
    "Load": "%",
    "Control": "%",
    "Level": "%",
    "SmallData": "MB",
    "Data": "GB",
    "Throughput": "MB/s",
    "Flow": "L/h",
    "Humidity": "%",
    "Energy": "mWh",
    "Time": "s",
}


def _read(obj, attribute, default=None):
    try:
        value = getattr(obj, attribute)
        return default if value is None else value
    except Exception:
        return default


def _number(value):
    if value is None:
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _text(value, default=""):
    try:
        return str(value) if value is not None else default
    except Exception:
        return default


def _category(hardware_type, sensor_type):
    if sensor_type == "Fan":
        return "fans"
    if hardware_type.startswith("Gpu"):
        return "gpu"
    return _CATEGORY_BY_HARDWARE.get(hardware_type, "other")


def normalize_sensor(hardware, sensor):
    """Return a safe, UI-independent dictionary for one detected sensor.

    Missing live values remain None. They are never converted to zero.
    LibreHardwareMonitor does not expose a universal average value, so this
    record intentionally leaves average unset for a future history layer.
    """
    hardware_name = _text(_read(hardware, "Name"), "Unknown hardware")
    hardware_type = _text(_read(hardware, "HardwareType"), "Unknown")
    name = _text(_read(sensor, "Name"), "Unnamed sensor")
    sensor_type = _text(_read(sensor, "SensorType"), "Unknown")
    identifier = _text(_read(sensor, "Identifier"), "")
    if not identifier:
        identifier = "|".join((hardware_type, hardware_name, sensor_type, name))

    value = _number(_read(sensor, "Value"))
    return {
        "id": identifier,
        "category": _category(hardware_type, sensor_type),
        "hardware_name": hardware_name,
        "hardware_type": hardware_type,
        "name": name,
        "sensor_type": sensor_type,
        "value": value,
        "unit": _UNIT_BY_TYPE.get(sensor_type, ""),
        "minimum": _number(_read(sensor, "Min")),
        "maximum": _number(_read(sensor, "Max")),
        "average": None,
        "status": "active" if value is not None else "unavailable",
        "source": "LibreHardwareMonitor",
    }
