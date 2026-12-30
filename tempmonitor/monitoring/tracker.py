

"""Alert evaluation, thermal tracking and tray tooltip formatting."""
import time
from ..config.settings import cfg
from ..constants import CPU_THROTTLE_TEMP, LOG_EVERY_SECONDS
from ..localization.text import tt, fmt_t, icon_num
from ..hardware.collector import nvidia_throttle
from ..storage.history import append_history
from ..shared import icons, state_lock, state, hist
def notify_user(title, msg):
    try:
        if icons:
            icons[0].notify(msg, title)
    except Exception:
        pass

class Tracker:
    def __init__(self):
        self.over = {"cpu": None, "gpu": None, "ram": None}
        self.last = {"cpu": 0.0, "gpu": 0.0, "cpu_thr": 0.0, "gpu_thr": 0.0, "ram": 0.0}
        self.peak_clock = 0.0
        self.cpu_cnt = 0
        self.gpu_thr = False
        self.gpu_thr_status = "unknown"
        self.gpu_check = 0.0
        self.last_log = 0.0

    def evaluate(self, d, now):
        a = cfg["alerts"]

        load = d["cpu_load"] or 0.0
        clock = d["cpu_clock"]
        if clock and load >= 60:
            self.peak_clock = max(self.peak_clock, clock)
        raw = False
        dist = d["cpu_dist"]
        if dist is not None and dist <= 3:
            raw = True
        elif (d["cpu"] is not None and d["cpu"] >= CPU_THROTTLE_TEMP and load >= 60
              and clock and self.peak_clock and clock < 0.8 * self.peak_clock):
            raw = True
        self.cpu_cnt = self.cpu_cnt + 1 if raw else 0
        d["cpu_thr"] = self.cpu_cnt >= 3

        g = d["gpu"]
        if g is not None and g >= 70:
            if now - self.gpu_check >= 6:
                throttle_result = nvidia_throttle()
                if throttle_result is True:
                    self.gpu_thr_status = "active"
                elif throttle_result is False:
                    self.gpu_thr_status = "inactive"
                else:
                    # Unsupported is not the same as confirmed no throttling.
                    self.gpu_thr_status = "unknown"
                self.gpu_thr = throttle_result is True
                self.gpu_check = now
        else:
            self.gpu_thr = False
            self.gpu_thr_status = "inactive" if g is not None else "unknown"
        d["gpu_thr"] = self.gpu_thr
        d["gpu_thr_status"] = self.gpu_thr_status

        cooldown = a["cooldown_min"] * 60
        for key in ("cpu", "gpu"):
            t = d[key]
            limit = a[f"{key}_limit"]
            if a["enabled"] and t is not None and t >= limit:
                if self.over[key] is None:
                    self.over[key] = now
                elif (now - self.over[key] >= a["seconds"]
                      and now - self.last[key] >= cooldown):
                    notify_user(tt("alert_title"),
                                tt(f"alert_{key}_msg", v=fmt_t(t), l=fmt_t(limit),
                                   s=int(now - self.over[key])))
                    self.last[key] = now
            else:
                self.over[key] = None

        ram = d.get("ram")
        if a["enabled"] and ram and ram["pct"] >= a["ram_limit"]:
            if self.over["ram"] is None:
                self.over["ram"] = now
            elif (now - self.over["ram"] >= a["seconds"]
                  and now - self.last["ram"] >= cooldown):
                notify_user(tt("alert_title"),
                            tt("alert_ram_msg", v=int(ram["pct"]), l=a["ram_limit"],
                               s=int(now - self.over["ram"])))
                self.last["ram"] = now
        else:
            self.over["ram"] = None

        if a["enabled"] and a["throttle"]:
            for key in ("cpu", "gpu"):
                if d[f"{key}_thr"] and now - self.last[f"{key}_thr"] >= cooldown:
                    notify_user(tt("alert_title"), tt(f"thr_msg_{key}"))
                    self.last[f"{key}_thr"] = now

        if cfg["health"]["enabled"] and now - self.last_log >= LOG_EVERY_SECONDS:
            if d["cpu"] is not None or d["gpu"] is not None:
                append_history(now, d["cpu"], d["cpu_load"], d["gpu"], d["gpu_load"])
            self.last_log = now

tracker = Tracker()

def snapshot():
    with state_lock:
        return state["data"], list(hist)

def fan_label(name):
    return cfg["fan_names"].get(name, name)

def build_tooltip(which, d):
    tip = cfg["tip"]
    lines = []
    if tip["name"]:
        lines.append(d["names"][which])

    if which == "cpu":
        head = f'{tt("temp")}: {fmt_t(d["cpu"])}'
        if tip["cpu_load"] and d["cpu_load"] is not None:
            head += f' | {tt("load")}: {d["cpu_load"]:.0f}%'
        lines.append(head)
        if d["cpu_thr"]:
            lines.append("⚠ " + tt("throttling"))
        if tip["cpu_power"] and d["cpu_power"] is not None:
            lines.append(f'{tt("power")}: {d["cpu_power"]:.0f} W')
        if tip["cpu_clock"] and d["cpu_clock"]:
            lines.append(f'{tt("clock")}: {d["cpu_clock"] / 1000:.2f} GHz')
        if tip.get("cpu_ram") and d.get("ram"):
            lines.append(f'RAM: {d["ram"]["pct"]:.0f}%')
        if tip["cpu_fans"]:
            if d["rpms"]:
                for n, v in d["rpms"][:3]:
                    lines.append(f"{fan_label(n)}: {v:.0f} RPM")
            else:
                lines.append(f'{tt("fan")}: N/A')
    else:
        head = f'{tt("temp")}: {fmt_t(d["gpu"])}'
        if tip["gpu_load"] and d["gpu_load"] is not None:
            head += f' | {tt("load")}: {d["gpu_load"]:.0f}%'
        lines.append(head)
        if d["gpu_thr"]:
            lines.append("⚠ " + tt("throttling"))
        if tip["gpu_hotspot"] and d["gpu_hotspot"] is not None:
            lines.append(f'{tt("hotspot")}: {fmt_t(d["gpu_hotspot"])}')
        if tip["gpu_power"] and d["gpu_power"] is not None:
            lines.append(f'{tt("power")}: {d["gpu_power"]:.0f} W')
        if tip["gpu_clock"] and d["gpu_clock"]:
            lines.append(f'{tt("clock")}: {d["gpu_clock"]:.0f} MHz')
        if tip["gpu_vram"] and d["vram_used"] is not None and d["vram_total"]:
            lines.append(f'{tt("vram")}: {d["vram_used"]:.0f}/{d["vram_total"]:.0f} MB')
        if tip["gpu_fan"]:
            txt = f'{tt("fan")}: {icon_num(None) if d["gpu_fan"] is None else int(round(d["gpu_fan"]))}%'
            if d["gpu_rpm"] is not None:
                txt += f' ({d["gpu_rpm"]:.0f} RPM)'
            lines.append(txt)

    out = ""
    for ln in lines:
        cand = ln if not out else out + "\n" + ln
        if len(cand) > 127:
            break
        out = cand
    return out or which.upper()
