"""Hardware capability summaries for diagnostics and support reports."""


def gpu_vendor(hardware_type, hardware_name=""):
    """Identify a GPU vendor from LibreHardwareMonitor metadata conservatively."""
    kind = str(hardware_type or "").lower()
    if not kind.startswith("gpu"):
        return None
    text = kind + " " + str(hardware_name or "").lower()
    if "nvidia" in text:
        return "NVIDIA"
    if "amd" in text or "ati" in text:
        return "AMD"
    if "intel" in text:
        return "Intel"
    if kind.startswith("gpu"):
        return "Unknown"
    return None


def build_hardware_diagnostics(devices, sensors, collection_errors=None):
    """Build a serializable capability report; no unsupported metric is inferred."""
    gpu_devices = []
    for device in devices or []:
        vendor = gpu_vendor(device.get("type"), device.get("name"))
        if vendor:
            gpu_devices.append({
                "name": device.get("name", "Unknown GPU"),
                "vendor": vendor,
                "status": device.get("status", "unknown"),
            })

    gpu_sensors = [s for s in (sensors or []) if s.get("category") == "gpu"]
    gpu_metrics = {}
    for sensor in gpu_sensors:
        key = sensor.get("sensor_type") or "Unknown"
        metric = gpu_metrics.setdefault(key, {"available": 0, "unavailable": 0})
        metric["available" if sensor.get("value") is not None else "unavailable"] += 1

    return {
        "devices_detected": len(devices or []),
        "devices_degraded": sum(1 for d in (devices or []) if d.get("status") != "available"),
        "gpu_devices": gpu_devices,
        "gpu_metrics": gpu_metrics,
        "gpu_throttling": {
            "status": "nvidia_smi_only",
            "note": "Generic AMD/Intel GPU throttling telemetry is not inferred; unknown is not reported as inactive.",
        },
        "collection_errors": list(collection_errors or []),
    }
