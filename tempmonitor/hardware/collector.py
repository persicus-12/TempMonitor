

"""Hardware discovery and live sensor collection."""
import ctypes, shutil, subprocess, time
from ..bootstrap import Computer
from ..constants import CREATE_NO_WINDOW
from .sensor_catalog import normalize_sensor
from .diagnostics import build_hardware_diagnostics
from .fan_curve import is_safe_fan_control_target
pc = None
_fan_control_cache = {}
_fan_control_active = set()

def init_hardware():
    global pc
    pc = Computer()
    pc.IsCpuEnabled = True
    pc.IsGpuEnabled = True
    pc.IsMotherboardEnabled = True
    pc.IsMemoryEnabled = True
    for prop in ("IsStorageEnabled", "IsNetworkEnabled", "IsBatteryEnabled"):
        try:
            setattr(pc, prop, True)
        except Exception:
            pass
    pc.Open()

def pick(cands, keys):
    if not cands:
        return None
    for key in keys:
        for name, v in cands:
            if key in name:
                return v
    return max(v for _, v in cands)

_nvidia_basic_cache = {"time": None, "value": (None, None)}
_NVIDIA_BASIC_CACHE_SECONDS = 5.0


def nvidia_smi_basic():
    """Return cached (GPU temperature, fan %) with a short refresh interval."""
    now = time.monotonic()
    cached_at = _nvidia_basic_cache["time"]
    if cached_at is not None and now - cached_at < _NVIDIA_BASIC_CACHE_SECONDS:
        return _nvidia_basic_cache["value"]
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=temperature.gpu,fan.speed",
             "--format=csv,noheader,nounits"],
            creationflags=CREATE_NO_WINDOW, text=True, timeout=3,
            stderr=subprocess.DEVNULL)
        t, f = [x.strip() for x in out.strip().splitlines()[0].split(",")]
        to_f = lambda x: float(x) if x.replace(".", "").isdigit() else None
        value = (to_f(t), to_f(f))
    except Exception:
        value = (None, None)
    _nvidia_basic_cache.update(time=now, value=value)
    return value

_THR_QUERIES = [
    "clocks_throttle_reasons.hw_thermal_slowdown,clocks_throttle_reasons.sw_thermal_slowdown",
    "clocks_event_reasons.hw_thermal_slowdown,clocks_event_reasons.sw_thermal_slowdown",
]
_thr_state = {"idx": None}

def nvidia_throttle():
    """True/False if NVIDIA reports thermal slowdown, None if unsupported."""
    if _thr_state["idx"] == -1:
        return None
    order = [_thr_state["idx"]] if _thr_state["idx"] is not None else range(len(_THR_QUERIES))
    for i in order:
        try:
            out = subprocess.check_output(
                ["nvidia-smi", f"--query-gpu={_THR_QUERIES[i]}",
                 "--format=csv,noheader,nounits"],
                creationflags=CREATE_NO_WINDOW, text=True, timeout=3,
                stderr=subprocess.DEVNULL)
            parts = [p.strip().lower() for p in out.strip().splitlines()[0].split(",")]
            _thr_state["idx"] = i
            if any(p == "active" for p in parts):
                return True
            if parts and all(p in ("not active", "inactive") for p in parts):
                return False
            return None
        except Exception:
            continue
    _thr_state["idx"] = -1
    return None

class _MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

GB = 1024.0 ** 3

def read_ram():
    """RAM + virtual memory straight from Windows (no extra dependency)."""
    try:
        m = _MEMSTAT()
        m.dwLength = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return {
            "total": m.ullTotalPhys / GB,
            "used": (m.ullTotalPhys - m.ullAvailPhys) / GB,
            "pct": float(m.dwMemoryLoad),
            "commit_total": m.ullTotalPageFile / GB,
            "commit_used": (m.ullTotalPageFile - m.ullAvailPageFile) / GB,
        }
    except Exception:
        return None

_drive_cache = {"t": 0.0, "v": []}

def read_drives(now):
    """Fixed drives (C:, D:, ...) with used / total space. Cached for 10 s."""
    if now - _drive_cache["t"] < 10:
        return _drive_cache["v"]
    out = []
    try:
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            if mask & (1 << i):
                root_ = f"{chr(65 + i)}:\\"
                if ctypes.windll.kernel32.GetDriveTypeW(root_) == 3:
                    try:
                        u = shutil.disk_usage(root_)
                        out.append({"name": root_[:2], "total": u.total / GB,
                                    "used": u.used / GB, "free": u.free / GB})
                    except Exception:
                        pass
    except Exception:
        pass
    _drive_cache.update(t=now, v=out)
    return out

def read_uptime():
    try:
        k = ctypes.windll.kernel32
        k.GetTickCount64.restype = ctypes.c_ulonglong
        return k.GetTickCount64() / 1000.0
    except Exception:
        return None

def summarize_hardware(devices, sensors):
    """Summarize observed hardware capability without treating missing data as zero."""
    by_category = {}
    for sensor in sensors:
        category = sensor.get("category", "other")
        entry = by_category.setdefault(category, {"total": 0, "active": 0, "unavailable": 0})
        entry["total"] += 1
        if sensor.get("value") is None:
            entry["unavailable"] += 1
        else:
            entry["active"] += 1
    return {
        "devices_detected": len(devices),
        "devices_degraded": sum(1 for device in devices if device.get("status") != "available"),
        "sensor_categories": by_category,
        "collection_error_count": 0,
    }


def read_all():
    d = {
        "names": {"cpu": "CPU", "gpu": "GPU"},
        "cpu": None, "gpu": None,
        "cpu_load": None, "gpu_load": None,
        "cpu_power": None, "gpu_power": None,
        "cpu_clock": None, "gpu_clock": None,
        "cpu_dist": None, "gpu_hotspot": None,
        "vram_used": None, "vram_total": None,
        "gpu_fan": None, "gpu_rpm": None,
        "rpms": [], "cpu_thr": False, "gpu_thr": False,
        "board_temps": [], "storage": [], "net": [], "battery": None,
        "sensors": [],
        "hardware_devices": [],
        "collection_errors": [],
        "hardware_status": {},
        "gpu_thr_status": "unknown",
        "ram": None, "drives": [], "uptime": None,
    }
    cpu_t, gpu_t, cpu_clocks, dist = [], [], [], []
    gpu_fan_pct, gpu_rpm = [], []
    bat = {}
    writable_fan_controls = {}

    def collect(hw):
        try:
            kind = str(hw.HardwareType)
            hardware_name = str(hw.Name)
        except Exception as exc:
            d["collection_errors"].append({
                "device": "Unknown hardware",
                "stage": "identify",
                "error": type(exc).__name__,
            })
            return
        try:
            hw.Update()
            updated = True
        except Exception as exc:
            updated = False
            d["collection_errors"].append({
                "device": hardware_name,
                "stage": "update",
                "error": type(exc).__name__,
            })
        d["hardware_devices"].append({
            "name": hardware_name,
            "type": kind,
            "status": "available" if updated else "degraded",
        })
        is_cpu = kind == "Cpu"
        is_gpu = kind.startswith("Gpu")
        is_board = kind in ("Motherboard", "SuperIO", "EmbeddedController")
        is_disk = kind == "Storage"
        is_net = kind == "Network"
        is_bat = kind == "Battery"
        if is_cpu and d["names"]["cpu"] == "CPU":
            d["names"]["cpu"] = hardware_name
        if is_gpu and d["names"]["gpu"] == "GPU":
            d["names"]["gpu"] = hardware_name
        disk = ({"name": hardware_name, "temp": None, "used": None, "activity": None,
                 "read": None, "write": None, "life": None} if is_disk else None)
        net = {"name": hardware_name, "down": None, "up": None} if is_net else None
        try:
            sensors = list(hw.Sensors)
        except Exception as exc:
            sensors = []
            d["collection_errors"].append({
                "device": hardware_name,
                "stage": "enumerate_sensors",
                "error": type(exc).__name__,
            })
        for sensor in sensors:
            sensor_data = normalize_sensor(hw, sensor)
            if not updated:
                sensor_data["value"] = None
                sensor_data["status"] = "unavailable"
                sensor_data["error"] = "hardware_update_failed"
            d["sensors"].append(sensor_data)
            if not updated:
                continue
            name = sensor_data["name"]
            val = sensor_data["value"]
            st = sensor_data["sensor_type"]
            # Only motherboard/Super-I/O fan outputs are eligible. GPU hardware
            # is excluded before inspecting controls, even when GPU temperature
            # is selected as the curve's input source.
            if st == "Control" and is_safe_fan_control_target(kind, hardware_name, name):
                try:
                    control = sensor.Control
                    if control is not None:
                        control_id = str(sensor_data["id"])
                        writable_fan_controls[control_id] = {
                            "control": control,
                            "name": name,
                            "hardware": hardware_name,
                            "minimum": float(control.MinSoftwareValue),
                            "maximum": float(control.MaxSoftwareValue),
                        }
                except Exception:
                    pass
            if val is None:
                continue
            if is_disk:
                if st == "Temperature":
                    disk["temp"] = max(disk["temp"] or 0.0, val)
                elif st == "Load":
                    if name == "Used Space":
                        disk["used"] = val
                    elif "Activity" in name:
                        disk["activity"] = val
                elif st == "Throughput":
                    if "Read" in name:
                        disk["read"] = val
                    elif "Write" in name:
                        disk["write"] = val
                elif st == "Level" and ("Life" in name or "Spare" in name):
                    disk["life"] = val
                continue
            if is_net:
                if st == "Throughput":
                    if "Download" in name:
                        net["down"] = val
                    elif "Upload" in name:
                        net["up"] = val
                continue
            if is_bat:
                if st == "Level" and "Charge" in name:
                    bat["level"] = val
                elif st == "Level" and "Degradation" in name:
                    bat["degradation"] = val
                elif st == "Power":
                    bat["rate"] = val
                continue
            if st == "Temperature":
                if is_board:
                    if 0 < val < 150:
                        d["board_temps"].append((name, val))
                elif is_cpu:
                    if "Distance to TjMax" in name:
                        dist.append(val)
                    else:
                        cpu_t.append((name, val))
                elif is_gpu:
                    if "Hot Spot" in name:
                        d["gpu_hotspot"] = val
                    else:
                        gpu_t.append((name, val))
            elif st == "Load":
                if is_cpu and name == "CPU Total":
                    d["cpu_load"] = val
                elif is_gpu and name == "GPU Core":
                    d["gpu_load"] = val
            elif st == "Power":
                if is_cpu and name == "CPU Package":
                    d["cpu_power"] = val
                elif is_gpu and (name == "GPU Package" or d["gpu_power"] is None):
                    d["gpu_power"] = val
            elif st == "Clock":
                if is_cpu and name.startswith("CPU Core #"):
                    cpu_clocks.append(val)
                elif is_gpu and name == "GPU Core":
                    d["gpu_clock"] = val
            elif st == "SmallData":
                if is_gpu and name == "GPU Memory Used":
                    d["vram_used"] = val
                elif is_gpu and name == "GPU Memory Total":
                    d["vram_total"] = val
            elif st == "Control":
                if is_gpu and "Fan" in name:
                    gpu_fan_pct.append((name, val))
            elif st == "Fan":
                if is_gpu:
                    gpu_rpm.append((name, val))
                elif val >= 0:
                    d["rpms"].append((name, val))
        if disk:
            d["storage"].append(disk)
        if net:
            d["net"].append(net)
        try:
            children = list(hw.SubHardware)
        except Exception as exc:
            children = []
            d["collection_errors"].append({
                "device": hardware_name,
                "stage": "enumerate_subhardware",
                "error": type(exc).__name__,
            })
        for sub in children:
            try:
                collect(sub)
            except Exception as exc:
                d["collection_errors"].append({
                    "device": hardware_name,
                    "stage": "collect_subhardware",
                    "error": type(exc).__name__,
                })

    try:
        hardware_items = list(pc.Hardware)
    except Exception as exc:
        hardware_items = []
        d["collection_errors"].append({
            "device": "Computer",
            "stage": "enumerate_hardware",
            "error": type(exc).__name__,
        })
    for hw in hardware_items:
        try:
            collect(hw)
        except Exception as exc:
            # One malformed device must not prevent collection of later devices.
            d["collection_errors"].append({
                "device": "Unknown hardware",
                "stage": "collect",
                "error": type(exc).__name__,
            })

    global _fan_control_cache
    _fan_control_cache = writable_fan_controls
    d["fan_controls"] = [
        {"id": key, "name": item["name"], "hardware": item["hardware"],
         "minimum": item["minimum"], "maximum": item["maximum"]}
        for key, item in writable_fan_controls.items()
    ]
    d["cpu"] = pick(cpu_t, ("Package", "Tctl", "Tdie", "CPU Total"))
    d["gpu"] = pick(gpu_t, ("GPU Core",))
    d["gpu_fan"] = pick(gpu_fan_pct, ("Fan",))
    d["gpu_rpm"] = max((v for _, v in gpu_rpm), default=None)
    d["rpms"] = sorted(d["rpms"])
    d["board_temps"] = sorted(d["board_temps"])
    d["battery"] = bat or None
    d["hardware_status"] = summarize_hardware(d["hardware_devices"], d["sensors"])
    d["hardware_status"]["collection_error_count"] = len(d["collection_errors"])
    d["hardware_diagnostics"] = build_hardware_diagnostics(
        d["hardware_devices"], d["sensors"], d["collection_errors"]
    )
    if cpu_clocks:
        d["cpu_clock"] = sum(cpu_clocks) / len(cpu_clocks)
    if dist:
        d["cpu_dist"] = min(dist)

    if d["gpu"] is None or d["gpu_fan"] is None:
        s_t, s_f = nvidia_smi_basic()
        if d["gpu"] is None:
            d["gpu"] = s_t
        if d["gpu_fan"] is None:
            d["gpu_fan"] = s_f

    d["ram"] = read_ram()
    d["drives"] = read_drives(time.time())
    d["uptime"] = read_uptime()
    return d




def apply_fan_curve(data):
    """Apply configured CPU/chassis fan curve on the hardware-monitor thread.

    Only explicitly selected motherboard/Super-I/O control IDs are touched.
    Disabling, losing a temperature input, or encountering a write failure
    returns selected outputs to firmware/BIOS default control.
    """
    global _fan_control_active
    from ..config.settings import cfg
    config = cfg.get("fan_curve", {})
    enabled = bool(config.get("enabled"))
    selected = set(config.get("targets", [])) if enabled else set()
    # Never trust a stale UI selection: only IDs discovered as eligible in the
    # current hardware scan can be used.
    selected.intersection_update(_fan_control_cache)
    source = config.get("source", "max_cpu_gpu")
    cpu_temp = data.get("cpu")
    gpu_temp = data.get("gpu")
    if source == "cpu":
        temperature = cpu_temp
    elif source == "gpu":
        temperature = gpu_temp
    else:
        available = [v for v in (cpu_temp, gpu_temp) if v is not None]
        temperature = max(available) if available else None

    points = config.get("points", [[35, 35], [50, 45], [65, 65], [80, 100]])
    # No valid selected targets or no valid temperature: restore BIOS control.
    if not enabled or not selected or temperature is None:
        for control_id in tuple(_fan_control_active):
            item = _fan_control_cache.get(control_id)
            if item:
                try:
                    item["control"].SetDefault()
                except Exception:
                    pass
        _fan_control_active.clear()
        return {"active": False, "applied": 0, "reason": "disabled_or_unavailable"}

    from .fan_curve import curve_percent, safe_percent
    applied = 0
    active_now = set()
    for control_id in selected:
        item = _fan_control_cache.get(control_id)
        if not item:
            continue
        control = item["control"]
        try:
            requested = safe_percent(curve_percent(temperature, points))
            minimum = max(30.0, item["minimum"])
            maximum = min(100.0, item["maximum"])
            if minimum > maximum:
                raise ValueError("unsupported fan control range")
            requested = max(minimum, min(maximum, requested))
            control.SetSoftware(float(requested))
            active_now.add(control_id)
            applied += 1
        except Exception:
            try:
                control.SetDefault()
            except Exception:
                pass
    for control_id in _fan_control_active - active_now:
        item = _fan_control_cache.get(control_id)
        if item:
            try:
                item["control"].SetDefault()
            except Exception:
                pass
    _fan_control_active = active_now
    return {"active": bool(active_now), "applied": applied, "temperature": temperature}


def restore_fan_defaults():
    """Restore firmware control for every fan output this process overrode."""
    global _fan_control_active
    for control_id in tuple(_fan_control_active):
        item = _fan_control_cache.get(control_id)
        if item:
            try:
                item["control"].SetDefault()
            except Exception:
                pass
    _fan_control_active.clear()
