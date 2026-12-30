
"""Configuration defaults, persistence and translated strings."""
import ctypes, json
from ..constants import CONFIG_FILE, log_error
def default_lang():
    try:
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return "fa" if (lid & 0x3FF) == 0x29 else "en"
    except Exception:
        return "en"

def default_config():
    return {
        "lang": default_lang(),
        "theme": "dark",
        "unit": "C",
        "interval": 2,
        "autostart": False,
        "widget": {
            "visible": False, "expanded": True, "opacity": 92,
            "x": None, "y": None, "width": 332,
            "cpu": True, "gpu": True, "ram": True,
            "temperature": True, "usage": True,
        },
        "monitor_geometry": "",
        "fan_curve": {
            "enabled": False,
            "source": "max_cpu_gpu",
            "targets": [],
            "points": [[35, 35], [50, 45], [65, 65], [80, 100]],
        },
        "dashboard": {
            "panels": {"cpu": True, "gpu": True, "ram": True, "storage": True,
                       "cooling": True, "network": True, "trends": True},
            "card_size": "standard", "mode": "expanded", "accent": "cyan",
        },
        "color_warm": 60,
        "color_hot": 80,
        "tip": {
            "name": True,
            "cpu_load": False, "cpu_power": False, "cpu_clock": False, "cpu_ram": False,
            "cpu_fans": True,
            "gpu_load": False, "gpu_power": False, "gpu_clock": False,
            "gpu_hotspot": False, "gpu_vram": False, "gpu_fan": True,
        },
        "fan_names": {"Fan #1": "CPU Fan", "Fan #2": "Case Fan"},
        "alerts": {
            "enabled": True, "cpu_limit": 90, "gpu_limit": 85,
            "seconds": 30, "cooldown_min": 5, "throttle": True, "ram_limit": 90,
        },
        "health": {"enabled": True},
        "custom_sensor_categories": [],
    }

def merge_config(base, extra):
    out = {}
    for k, v in base.items():
        if k == "fan_names":
            out[k] = dict(extra.get(k, v)) if isinstance(extra.get(k, v), dict) else dict(v)
        elif isinstance(v, dict):
            sub = extra.get(k)
            out[k] = merge_config(v, sub if isinstance(sub, dict) else {})
        else:
            out[k] = extra.get(k, v)
    return out

cfg = default_config()

def _bounded_int(value, default, minimum, maximum):
    """Return a bounded integer, rejecting booleans and malformed values."""
    if isinstance(value, bool):
        return default
    try:
        # Avoid accepting lossy conversions such as 3.7 -> 3.
        if isinstance(value, float) and not value.is_integer():
            return default
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return max(minimum, min(maximum, parsed))


def _bool(value, default):
    return value if isinstance(value, bool) else default


def validate_config(data):
    """Normalize persisted settings against the supported application schema."""
    defaults = default_config()
    source = merge_config(defaults, data if isinstance(data, dict) else {})
    result = source

    result["lang"] = source["lang"] if source["lang"] in ("en", "fa") else defaults["lang"]
    result["theme"] = source["theme"] if source["theme"] in ("dark", "light", "auto") else "dark"
    result["unit"] = source["unit"] if source["unit"] in ("C", "F") else "C"
    result["interval"] = _bounded_int(source["interval"], 2, 1, 10)
    result["autostart"] = _bool(source["autostart"], False)
    result["color_warm"] = _bounded_int(source["color_warm"], 60, 20, 179)
    result["color_hot"] = _bounded_int(source["color_hot"], 80, result["color_warm"] + 1, 180)

    for section in ("tip", "health"):
        for key, default in defaults[section].items():
            result[section][key] = _bool(result[section].get(key), default)

    widget_defaults = defaults["widget"]
    widget = result["widget"]
    for key in ("visible", "expanded", "cpu", "gpu", "ram", "temperature", "usage"):
        widget[key] = _bool(widget.get(key), widget_defaults[key])
    widget["opacity"] = _bounded_int(widget.get("opacity"), 92, 10, 100)
    widget["width"] = _bounded_int(widget.get("width"), 332, 220, 1000)
    for key in ("x", "y"):
        value = widget.get(key)
        widget[key] = _bounded_int(value, None, -100000, 100000) if value is not None else None

    alerts = result["alerts"]
    for key, default in (("enabled", True), ("throttle", True)):
        alerts[key] = _bool(alerts.get(key), default)
    alerts["cpu_limit"] = _bounded_int(alerts.get("cpu_limit"), 90, 30, 120)
    alerts["gpu_limit"] = _bounded_int(alerts.get("gpu_limit"), 85, 30, 120)
    alerts["ram_limit"] = _bounded_int(alerts.get("ram_limit"), 90, 50, 99)
    alerts["seconds"] = _bounded_int(alerts.get("seconds"), 30, 5, 3600)
    alerts["cooldown_min"] = _bounded_int(alerts.get("cooldown_min"), 5, 1, 1440)

    raw_fans = result.get("fan_names")
    result["fan_names"] = {
        str(name)[:100]: str(label).strip()[:100]
        for name, label in raw_fans.items()
        if isinstance(name, str) and isinstance(label, str) and label.strip()
    } if isinstance(raw_fans, dict) else dict(defaults["fan_names"])

    geometry = result.get("monitor_geometry")
    result["monitor_geometry"] = geometry[:100] if isinstance(geometry, str) else ""
    fan_curve = result["fan_curve"]
    fan_curve["enabled"] = _bool(fan_curve.get("enabled"), False)
    fan_curve["source"] = fan_curve.get("source") if fan_curve.get("source") in ("cpu", "gpu", "max_cpu_gpu") else "max_cpu_gpu"
    raw_targets = fan_curve.get("targets", [])
    fan_curve["targets"] = list(dict.fromkeys(
        str(value)[:300] for value in raw_targets
        if isinstance(value, str) and value.strip()
    ))[:32] if isinstance(raw_targets, list) else []
    raw_points = fan_curve.get("points", [])
    safe_points = []
    if isinstance(raw_points, list) and len(raw_points) == 4:
        for point in raw_points:
            if not isinstance(point, (list, tuple)) or len(point) != 2:
                safe_points = []
                break
            temp = _bounded_int(point[0], -1, 25, 95)
            speed = _bounded_int(point[1], -1, 30, 100)
            if temp < 0 or speed < 0:
                safe_points = []
                break
            safe_points.append([temp, speed])
    if (len(safe_points) != 4
            or any(safe_points[i][0] >= safe_points[i+1][0] for i in range(3))
            or any(safe_points[i][1] > safe_points[i+1][1] for i in range(3))):
        safe_points = [list(point) for point in defaults["fan_curve"]["points"]]
    fan_curve["points"] = safe_points

    dashboard = result["dashboard"]
    panel_defaults = defaults["dashboard"]["panels"]
    panels = dashboard.get("panels", {})
    dashboard["panels"] = {
        key: _bool(panels.get(key), default)
        for key, default in panel_defaults.items()
    } if isinstance(panels, dict) else dict(panel_defaults)
    dashboard["card_size"] = dashboard.get("card_size") if dashboard.get("card_size") in ("compact", "standard", "large") else "standard"
    dashboard["mode"] = dashboard.get("mode") if dashboard.get("mode") in ("compact", "expanded") else "expanded"
    dashboard["accent"] = dashboard.get("accent") if dashboard.get("accent") in ("cyan", "violet", "emerald", "blue", "amber") else "cyan"

    raw_categories = result.get("custom_sensor_categories", [])
    categories, seen_ids = [], set()
    if isinstance(raw_categories, list):
        for item in raw_categories:
            if not isinstance(item, dict):
                continue
            category_id = str(item.get("id", "")).strip()[:100]
            name = str(item.get("name", "")).strip()[:60]
            sensor_ids = item.get("sensor_ids", [])
            if not category_id or not name or category_id in seen_ids:
                continue
            if not isinstance(sensor_ids, list):
                sensor_ids = []
            clean_ids = list(dict.fromkeys(
                str(sensor_id).strip()[:200] for sensor_id in sensor_ids
                if isinstance(sensor_id, (str, int)) and not isinstance(sensor_id, bool)
                and str(sensor_id).strip()
            ))
            categories.append({"id": category_id, "name": name, "sensor_ids": clean_ids})
            seen_ids.add(category_id)
    result["custom_sensor_categories"] = categories
    return result


def load_config():
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = {}
    except (OSError, UnicodeError, json.JSONDecodeError):
        log_error("Unable to read application configuration; defaults were loaded.")
        data = {}
    merged = validate_config(data)
    _update_mapping_in_place(cfg, merged)
    return cfg


def _update_mapping_in_place(target, source):
    """Update nested config mappings without invalidating live UI references."""
    for key in list(target):
        if key not in source:
            del target[key]
    for key, value in source.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _update_mapping_in_place(target[key], value)
        else:
            target[key] = value


def save_config():
    """Persist configuration atomically; return False rather than hiding failure."""
    import os
    import tempfile
    directory = os.path.dirname(CONFIG_FILE) or "."
    temp_path = None
    try:
        os.makedirs(directory, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(prefix=".config-", suffix=".tmp", dir=directory)
        normalized = validate_config(cfg)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(normalized, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp_path, CONFIG_FILE)
        temp_path = None
        _update_mapping_in_place(cfg, normalized)
        return True
    except (OSError, TypeError, ValueError):
        log_error("Unable to save application configuration.")
        return False
    finally:
        if temp_path:
            try:
                os.remove(temp_path)
            except OSError:
                pass

STR = {
    "en": {
        "widget": "Floating widget", "expanded": "Expanded view",
        "opacity": "Opacity", "usage": "Usage", "hide_widget": "Hide widget",
        "open": "Open monitor", "settings": "Settings", "quit": "Quit",
        "unit_menu": "Temperature unit", "lang_menu": "Language", "theme_menu": "Theme",
        "temp": "Temp", "load": "Load", "power": "Power", "clock": "Clock",
        "hotspot": "Hot spot", "vram": "VRAM", "fan": "Fan", "throttling": "Throttling",
        "monitor_title": "TempMonitor - Live",
        "live_sub": "Live hardware monitor",
        "status_ok": "All good",
        "tab_overview": "Overview", "tab_system": "System",
        "ram_title": "Memory (RAM)", "ram_used": "Used", "ram_avail": "Available",
        "ram_commit": "Virtual memory", "storage_title": "Drives",
        "disks_title": "Physical disks", "net_title": "Network",
        "net_down": "Download", "net_up": "Upload", "sys_title": "System",
        "uptime": "Uptime", "battery": "Battery", "none": "No data",
        "tip_cpu_ram": "Memory (RAM) usage", "alert_ram_limit": "RAM alert above (%)",
        "alert_ram_msg": "RAM usage is {v}% (limit {l}%) for {s} seconds.",
        "chart_title": "Temperature - last 10 minutes",
        "now": "now", "no_data_yet": "Waiting for data...",
        "thr_ok": "No heat-related throttling detected.",
        "thr_cpu": "WARNING: the CPU is throttling (too hot, it slows itself down).",
        "thr_gpu": "WARNING: the GPU is throttling (too hot, it slows itself down).",
        "health_title": "Cooling health",
        "health_collecting": "collecting data... {pct}% (needs {days} days of use)",
        "health_nodata": "not enough samples at normal load yet",
        "health_off": "History recording is off (turn it on in Settings > Health).",
        "health_good": "Good - cooling works like before.",
        "health_warn": "Slightly worse than before - check dust and fans.",
        "health_bad": "Much hotter than before - clean dust, check fans, maybe renew thermal paste.",
        "health_detail": "was {base}, now {rec} at similar load",
        "outof": "/100",
        "health_note": "This is only an estimate. Room temperature and season also change temperatures.",
        "btn_settings": "Settings", "btn_close": "Close", "btn_save": "Save",
        "btn_cancel": "Cancel", "btn_clear": "Clear history", "btn_yes": "Yes", "btn_ok": "OK",
        "settings_title": "TempMonitor - Settings",
        "tab_general": "General", "tab_tooltip": "Tooltip", "tab_alerts": "Alerts",
        "tab_health": "Health",
        "lang_label": "Language", "unit_label": "Temperature unit",
        "theme_label": "Theme", "theme_dark": "Dark", "theme_light": "Light",
        "theme_auto": "System",
        "interval_label": "Update every (seconds)",
        "autostart": "Start with Windows",
        "warm_label": "Icon turns orange from (C)", "hot_label": "Icon turns red from (C)",
        "tip_hint": "Choose what appears when you hover over an icon. Windows limits the tooltip to about 127 characters, so extra lines may be cut.",
        "tip_name": "Hardware name",
        "tip_cpu_load": "CPU load", "tip_cpu_power": "CPU power (W)",
        "tip_cpu_clock": "CPU clock", "tip_cpu_fans": "Motherboard fans",
        "tip_gpu_load": "GPU load", "tip_gpu_power": "GPU power (W)",
        "tip_gpu_clock": "GPU clock", "tip_gpu_hotspot": "GPU hot spot",
        "tip_gpu_vram": "GPU memory used", "tip_gpu_fan": "GPU fan",
        "fan_names_title": "Fan names",
        "fan_names_none": "No fans detected yet.",
        "alerts_enable": "Enable temperature alerts",
        "alert_cpu_limit": "CPU alert above (C)", "alert_gpu_limit": "GPU alert above (C)",
        "alert_seconds": "...for at least (seconds)",
        "alert_cooldown": "Do not repeat for (minutes)",
        "alert_throttle": "Also notify when throttling is detected",
        "health_enable": "Record temperature history (needed for the cooling health score)",
        "health_info": "History: {rows} samples over {days} days",
        "health_expl": "One sample per minute is saved only on this PC. After {d} days the app compares your recent temperatures with your first days at a similar load.",
        "confirm_clear": "Delete all saved history?", "cleared": "History cleared.",
        "autostart_fail": "Could not change the startup setting.",
        "alert_title": "Temperature warning",
        "alert_cpu_msg": "CPU is at {v} (limit {l}) for {s} seconds.",
        "alert_gpu_msg": "GPU is at {v} (limit {l}) for {s} seconds.",
        "thr_msg_cpu": "The CPU is throttling: it is too hot and slows itself down. Check fans, dust and thermal paste.",
        "thr_msg_gpu": "The GPU is throttling: it is too hot and slows itself down. Check fans, dust and case airflow.","tab_sensors": "Sensors",


        "sensor_search": "Search sensors...",
        "sensor_category": "Category",
        "sensor_hardware": "Hardware",
        "sensor_name": "Sensor",
        "sensor_type": "Type",
        "sensor_current": "Current",
        "sensor_min": "Min",
        "sensor_max": "Max",
        "sensor_active_only": "Active only",
        "sensor_export_csv": "Export CSV",
        "sensor_count": "{count} sensors",
        "sensor_all": "All categories",
        "sensor_cpu": "CPU",
        "sensor_gpu": "GPU",
        "sensor_motherboard": "Motherboard",
        "sensor_ram": "RAM",
        "sensor_storage": "Storage",
        "sensor_fans": "Fans",
        "sensor_other": "Other",
        "sensor_manage_custom": "Custom categories",
        "sensor_custom_title": "Manage custom sensor categories",
        "sensor_custom_create": "Create",
        "sensor_custom_rename": "Rename",
        "sensor_custom_delete": "Delete",
        "sensor_custom_add": "Add sensor",
        "sensor_custom_remove": "Remove sensor",
        "sensor_custom_available": "Available sensors",
        "sensor_custom_assigned": "Sensors in category",
        "sensor_custom_search": "Search available sensors...",
        "sensor_custom_name": "Category name",
        "sensor_custom_exists": "A category with this name already exists.",
        "sensor_custom_confirm_delete": "Delete this category?",
        "sensor_custom_unavailable": "Unavailable",
        "sensor_custom_prefix": "Custom: {name}",
        "sensor_custom_context_add": "Add to custom category",
        "sensor_custom_no_categories": "No custom categories yet",
    },
    "fa": {
        "widget": "ابزارک شناور", "expanded": "نمای گسترده",
        "opacity": "شفافیت", "usage": "مصرف", "hide_widget": "پنهان کردن ابزارک",
        "open": "باز کردن مانیتور", "settings": "تنظیمات", "quit": "خروج",
        "unit_menu": "واحد دما", "lang_menu": "زبان", "theme_menu": "پوسته",
        "temp": "دما", "load": "بار", "power": "توان", "clock": "فرکانس",
        "hotspot": "نقطه داغ", "vram": "حافظه گرافیک", "fan": "فن", "throttling": "افت عملکرد",
        "monitor_title": "TempMonitor - مانیتور زنده",
        "live_sub": "مانیتور زنده سخت‌افزار",
        "status_ok": "همه‌چیز خوب",
        "tab_overview": "نمای کلی", "tab_system": "سیستم",
        "ram_title": "حافظه (RAM)", "ram_used": "مصرف‌شده", "ram_avail": "آزاد",
        "ram_commit": "حافظه مجازی", "storage_title": "درایوها",
        "disks_title": "دیسک‌های فیزیکی", "net_title": "شبکه",
        "net_down": "دانلود", "net_up": "آپلود", "sys_title": "سیستم",
        "uptime": "مدت روشن بودن", "battery": "باتری", "none": "داده‌ای نیست",
        "tip_cpu_ram": "مصرف حافظه (RAM)", "alert_ram_limit": "هشدار RAM بالاتر از (%)",
        "alert_ram_msg": "مصرف RAM برابر {v}% است (حد {l}%) و {s} ثانیه است که بالاست.",
        "chart_title": "دما - ۱۰ دقیقه اخیر",
        "now": "اکنون", "no_data_yet": "در انتظار داده...",
        "thr_ok": "افت عملکرد ناشی از گرما دیده نمی‌شود.",
        "thr_cpu": "هشدار: پردازنده به‌خاطر گرما سرعتش را کم کرده است.",
        "thr_gpu": "هشدار: کارت گرافیک به‌خاطر گرما سرعتش را کم کرده است.",
        "health_title": "سلامت خنک‌کننده",
        "health_collecting": "در حال جمع‌آوری داده... {pct}% (حداقل {days} روز استفاده لازم است)",
        "health_nodata": "هنوز نمونه کافی در بار متوسط جمع نشده است",
        "health_off": "ثبت تاریخچه خاموش است (در تنظیمات، بخش سلامت روشنش کنید).",
        "health_good": "خوب - خنک‌کننده مثل قبل کار می‌کند.",
        "health_warn": "کمی بدتر از قبل - گردوغبار و فن‌ها را بررسی کنید.",
        "health_bad": "خیلی داغ‌تر از قبل - گردوغبار را تمیز کنید، فن‌ها را چک کنید، شاید خمیر سیلیکون لازم باشد.",
        "health_detail": "قبلاً {base}، الان {rec} در بار مشابه",
        "outof": "از ۱۰۰",
        "health_note": "این فقط یک تخمین است. دمای اتاق و فصل هم روی دماها اثر می‌گذارد.",
        "btn_settings": "تنظیمات", "btn_close": "بستن", "btn_save": "ذخیره",
        "btn_cancel": "انصراف", "btn_clear": "پاک کردن تاریخچه", "btn_yes": "بله", "btn_ok": "باشه",
        "settings_title": "TempMonitor - تنظیمات",
        "tab_general": "عمومی", "tab_tooltip": "اطلاعات تولتیپ", "tab_alerts": "هشدارها",
        "tab_health": "سلامت",
        "lang_label": "زبان", "unit_label": "واحد دما",
        "theme_label": "پوسته", "theme_dark": "تیره", "theme_light": "روشن",
        "theme_auto": "سیستم",
        "interval_label": "فاصله به‌روزرسانی (ثانیه)",
        "autostart": "اجرا همراه ویندوز",
        "warm_label": "رنگ آیکون از این دما نارنجی شود (C)",
        "hot_label": "رنگ آیکون از این دما قرمز شود (C)",
        "tip_hint": "انتخاب کنید با بردن ماوس روی آیکون چه چیزی نشان داده شود. ویندوز تولتیپ را به حدود ۱۲۷ حرف محدود می‌کند، پس خط‌های اضافه ممکن است بریده شوند.",
        "tip_name": "اسم سخت‌افزار",
        "tip_cpu_load": "بار پردازنده", "tip_cpu_power": "توان پردازنده (وات)",
        "tip_cpu_clock": "فرکانس پردازنده", "tip_cpu_fans": "فن‌های مادربرد",
        "tip_gpu_load": "بار کارت گرافیک", "tip_gpu_power": "توان کارت گرافیک (وات)",
        "tip_gpu_clock": "فرکانس کارت گرافیک", "tip_gpu_hotspot": "نقطه داغ کارت گرافیک",
        "tip_gpu_vram": "حافظه گرافیک مصرف‌شده", "tip_gpu_fan": "فن کارت گرافیک",
        "fan_names_title": "اسم فن‌ها",
        "fan_names_none": "هنوز فنی شناسایی نشده است.",
        "alerts_enable": "فعال‌سازی هشدار دما",
        "alert_cpu_limit": "هشدار پردازنده بالاتر از (C)",
        "alert_gpu_limit": "هشدار کارت گرافیک بالاتر از (C)",
        "alert_seconds": "...حداقل به مدت (ثانیه)",
        "alert_cooldown": "تکرار نشود تا (دقیقه)",
        "alert_throttle": "هنگام افت عملکرد (Throttling) هم اطلاع بده",
        "health_enable": "ثبت تاریخچه دما (لازم برای امتیاز سلامت خنک‌کننده)",
        "health_info": "تاریخچه: {rows} نمونه در {days} روز",
        "health_expl": "هر دقیقه یک نمونه فقط روی همین کامپیوتر ذخیره می‌شود. بعد از {d} روز، دماهای اخیر با روزهای اول در بار مشابه مقایسه می‌شود.",
        "confirm_clear": "همه تاریخچه ذخیره‌شده پاک شود؟", "cleared": "تاریخچه پاک شد.",
        "autostart_fail": "تغییر اجرای خودکار ممکن نشد.",
        "alert_title": "هشدار دما",
        "alert_cpu_msg": "دمای پردازنده {v} است (حد {l}) و {s} ثانیه است که بالاست.",
        "alert_gpu_msg": "دمای کارت گرافیک {v} است (حد {l}) و {s} ثانیه است که بالاست.",
        "thr_msg_cpu": "پردازنده برای محافظت از خودش سرعتش را کم کرده چون خیلی داغ است. فن‌ها، گردوغبار و خمیر سیلیکون را بررسی کنید.",
        "thr_msg_gpu": "کارت گرافیک برای محافظت از خودش سرعتش را کم کرده چون خیلی داغ است. فن‌ها، گردوغبار و جریان هوای کیس را بررسی کنید.",



        "tab_sensors": "سنسورها",
        "sensor_search": "جست‌وجوی سنسورها...",
        "sensor_category": "دسته‌بندی",
        "sensor_hardware": "سخت‌افزار",
        "sensor_name": "نام سنسور",
        "sensor_type": "نوع",
        "sensor_current": "مقدار فعلی",
        "sensor_min": "حداقل",
        "sensor_max": "حداکثر",
        "sensor_active_only": "فقط سنسورهای فعال",
        "sensor_export_csv": "خروجی CSV",
        "sensor_count": "{count} سنسور",
        "sensor_all": "همه دسته‌ها",
        "sensor_cpu": "پردازنده",
        "sensor_gpu": "کارت گرافیک",
        "sensor_motherboard": "مادربرد",
        "sensor_ram": "حافظه RAM",
        "sensor_storage": "حافظه ذخیره‌سازی",
        "sensor_fans": "فن‌ها",
        "sensor_other": "سایر",
        "sensor_manage_custom": "دسته‌بندی‌های سفارشی",
        "sensor_custom_title": "مدیریت دسته‌بندی‌های سفارشی سنسورها",
        "sensor_custom_create": "ایجاد",
        "sensor_custom_rename": "تغییر نام",
        "sensor_custom_delete": "حذف",
        "sensor_custom_add": "افزودن سنسور",
        "sensor_custom_remove": "حذف سنسور",
        "sensor_custom_available": "سنسورهای موجود",
        "sensor_custom_assigned": "سنسورهای این دسته",
        "sensor_custom_search": "جست‌وجوی سنسورهای موجود...",
        "sensor_custom_name": "نام دسته‌بندی",
        "sensor_custom_exists": "دسته‌بندی با این نام وجود دارد.",
        "sensor_custom_confirm_delete": "این دسته‌بندی حذف شود؟",
        "sensor_custom_unavailable": "در دسترس نیست",
        "sensor_custom_prefix": "سفارشی: {name}",
        "sensor_custom_context_add": "افزودن به دسته‌بندی سفارشی",
        "sensor_custom_no_categories": "هنوز دسته‌بندی سفارشی ندارید",
    },
}
