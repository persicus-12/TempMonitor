

"""Tkinter presentation layer: themes, reusable widgets and application windows."""
import csv, math, os, re, socket, statistics, time, tkinter as tk, tkinter.font as tkfont
from ..bootstrap import Image, ImageDraw, ImageFont
from ..config.settings import *
from ..constants import APP_NAME, HEALTH_MIN_DAYS
from ..localization.text import *
from ..presentation import *
from ..hardware.collector import *
from ..storage.history import *
from ..monitoring.tracker import *
from ..shared import *
from ..utils.autostart import set_autostart



from .gauges import meter
from .layout import viewport, responsive_cards, pair, ensure_visible
from .sensor_explorer import build_sensor_explorer

# new
from .process_monitor import build_process_monitor
from .design_system import PALETTES, configure_ttk_styles, page_heading
from .dashboard import active_network, dashboard_status, NetworkTrend
from .network_chart import NetworkChart
from .personalization import (
    themed_palette, accent_replacements, retint_widget_tree, card_metrics,
)

from tkinter import ttk, filedialog, messagebox


root = None
settings_win = None
monitor_win = None
C = {}
SCALE = 1.0
FONT_FAMILY = "Segoe UI"

def system_is_dark():
    try:
        import winreg
        k = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except Exception:
        return True

def apply_theme():
    mode = cfg.get("theme", "dark")
    dark = system_is_dark() if mode == "auto" else mode != "light"
    C.clear()
    C.update(themed_palette(dark, cfg.get("dashboard", {}).get("accent", "cyan")))


def sc(px):
    return int(round(px * SCALE))

def blend(a, b, t):
    """Mix two #rrggbb colors. t = weight of a."""
    try:
        ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
        cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
        return "#%02x%02x%02x" % tuple(int(x * t + y * (1 - t)) for x, y in zip(ca, cb))
    except Exception:
        return a

def col(x):
    return C.get(x, x)

def pick_font():
    """Persian: prefer Vazirmatn & friends if installed, otherwise Segoe UI."""
    global FONT_FAMILY
    try:
        fams = set(tkfont.families())
        wanted = (("Vazirmatn", "Vazir", "IRANSansX", "IRANSans", "Segoe UI")
                  if is_rtl() else ("Segoe UI Variable Display", "Segoe UI Variable Text", "Segoe UI"))
        for f in wanted:
            if f in fams:
                FONT_FAMILY = f
                return
    except Exception:
        pass
    FONT_FAMILY = "Segoe UI"

def F(size=10, bold=False):
    return (FONT_FAMILY, max(9, size), "bold" if bold else "normal")

def ui_temp_color(t):
    if t is None:
        return C["muted"]
    if t < cfg["color_warm"]:
        return C["good"]
    if t < cfg["color_hot"]:
        return C["warn"]
    return C["bad"]

def style_titlebar(win):
    """Dark / light native title bar (Windows 10 1809+ / 11)."""
    if os.name != "nt":
        return
    try:
        win.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(win.winfo_id()) or win.winfo_id()
        val = ctypes.c_int(1 if C.get("dark") else 0)
        for attr in (20, 19):
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)) == 0:
                break
    except Exception:
        pass

root = None
settings_win = None
monitor_win = None

def _alive(win):
    try:
        return win is not None and bool(win.winfo_exists())
    except Exception:
        return False

def side_start():
    return "right" if is_rtl() else "left"

def side_end():
    return "left" if is_rtl() else "right"

def anchor_start():
    return "e" if is_rtl() else "w"

def L(parent, text="", size=10, bold=False, fg="text", bg=None, px=0, ch=None, **kw):
    """Label. Persian: right aligned + pre-wrapped; English: native wraplength."""
    opts = dict(text=rtl(text, ch), font=F(size, bold), fg=col(fg),
                bg=col(bg) if bg else parent.cget("bg"), bd=0)
    if is_rtl():
        opts.update(anchor="e", justify="right")
    else:
        opts.update(anchor="w", justify="left")
        if px:
            opts["wraplength"] = sc(px)
    opts.update(kw)
    label = tk.Label(parent, **opts)
    if px:
        label.bind("<Configure>", lambda e: label.configure(wraplength=max(1,min(sc(px),e.width-4))))
    return label

def settext(widget, text, ch=None):
    widget.config(text=rtl(text, ch))

def card(parent, pad=14):
    """Crisp framed surface with a subtle two-tone illuminated top edge."""
    outer = tk.Frame(
        parent, bg=C["card"], highlightthickness=1,
        highlightbackground=C["border"], highlightcolor=C["accent"],
    )
    sheen = tk.Canvas(outer, height=sc(3), bg=C["card"], highlightthickness=0, bd=0)
    sheen.pack(fill="x", side="top")
    def draw_sheen(event):
        sheen.delete("sheen")
        sheen.create_line(0, 0, event.width, 0,
                          fill=blend(C["gloss"], C["card"], 0.46), tags="sheen")
        sheen.create_line(0, 1, event.width, 1,
                          fill=blend(C["accent"], C["card"], 0.10), tags="sheen")
    sheen.bind("<Configure>", draw_sheen)
    inner = tk.Frame(outer, bg=C["card"])
    inner.pack(fill="both", expand=True, padx=sc(pad), pady=(sc(max(2, pad-2)), sc(pad)))
    return outer, inner

def chip(parent, text, color="accent", bg="card"):
    return tk.Label(parent, text=text, font=F(8, True), fg=C["link"] if color == "accent" else col(color),
                    bg=blend(col(color), col(bg), 0.16), padx=sc(8), pady=sc(2))

def pill(cv, x0, y0, x1, y1, fill):
    h = y1 - y0
    r = h / 2
    cv.create_oval(x0, y0, x0 + h, y1, fill=fill, outline=fill)
    cv.create_oval(x1 - h, y0, x1, y1, fill=fill, outline=fill)
    cv.create_rectangle(x0 + r, y0, x1 - r, y1, fill=fill, outline=fill)

def Btn(parent, text, command, kind="primary"):
    def colors():
        if kind == "primary":
            return C["accent"], C["on_accent"], C["accent_h"]
        if kind == "danger":
            return (blend(C["bad"], C["card"], 0.16), C["bad"],
                    blend(C["bad"], C["card"], 0.30))
        return C["card2"], C["text"], C["hover"]

    bg, fg, hov = colors()
    b = tk.Label(
        parent, text=rtl(text), font=F(9, True), bg=bg, fg=fg,
        padx=sc(17), pady=sc(9), cursor="hand2",
        highlightthickness=1, highlightbackground=bg,
        highlightcolor=C["link"], takefocus=True,
    )
    b.bind("<Enter>", lambda e: b.config(bg=colors()[2]))
    b.bind("<Leave>", lambda e: b.config(bg=colors()[0]))
    b.bind("<Button-1>", lambda e: b.config(bg=blend(colors()[1], colors()[0], .18)))
    def release(event):
        if 0 <= event.x < b.winfo_width() and 0 <= event.y < b.winfo_height():
            b.config(bg=colors()[2])
            command()
    b.bind("<ButtonRelease-1>", release)
    for key in ("<Return>", "<space>"):
        b.bind(key, lambda e: command())
    return b


class Toggle(tk.Canvas):
    def __init__(self, parent, var):
        self.w, self.h = sc(42), sc(24)
        super().__init__(parent, width=self.w, height=self.h, bg=parent.cget("bg"),
                         highlightthickness=0, cursor="hand2")
        self.var = var
        self.configure(takefocus=True, highlightthickness=1, highlightbackground=parent.cget("bg"), highlightcolor=C["link"])
        for key in ("<Button-1>", "<space>"):
            self.bind(key, lambda e: var.set(not var.get()))
        var.trace_add("write", lambda *a: self.draw())
        self.draw()

    def draw(self):
        try:
            self.delete("all")
            on = bool(self.var.get())
            track = blend(C["accent"], C["card"], 0.82) if on else C["track"]
            pill(self, 0, 0, self.w, self.h, track)
            pad = sc(3)
            d = self.h - 2 * pad
            x = self.w - pad - d if on else pad
            self.create_oval(x, pad, x + d, pad + d, fill="#ffffff", outline="#ffffff")
        except tk.TclError:
            pass

class Segmented(tk.Frame):
    def __init__(self, parent, items, var):
        super().__init__(parent, bg=C["card2"], padx=sc(4), pady=sc(4),
                         highlightthickness=1, highlightbackground=C["border"])
        self.var = var
        self.btns = []
        for text, value in items:
            b = tk.Label(self, text=text, font=F(9, True), padx=sc(13), pady=sc(6),
                         cursor="hand2", bd=0)
            b.pack(side=side_start(), padx=sc(1))
            b.configure(takefocus=True, highlightthickness=1, highlightbackground=C["track"], highlightcolor=C["link"])
            for key in ("<Button-1>", "<space>", "<Return>"):
                b.bind(key, lambda e, v=value: var.set(v))
            b.bind("<Enter>", lambda e, w=b, v=value: w.config(bg=C["hover"]) if var.get()!=v else None)
            b.bind("<Leave>", lambda e: self.draw())
            self.btns.append((b, value))
        var.trace_add("write", lambda *a: self.draw())
        self.draw()

    def draw(self):
        for b, v in self.btns:
            sel = self.var.get() == v
            try:
                b.config(bg=C["accent"] if sel else C["card2"],
                         fg=C["on_accent"] if sel else C["muted"])
            except tk.TclError:
                pass

class SidebarNav(tk.Frame):
    """Vertical navigation used by the premium control-center shell."""
    ICONS = {"overview": "⌂", "system": "▦", "health": "♡", "sensors": "◉", "process": "≋", "fan_curve": "◉"}

    def __init__(self, parent, items, var):
        super().__init__(parent, bg=C["card"])
        self.var = var
        self.items = items
        self.btns = []
        self.compact = False
        self.labels = {}
        for title, key in items:
            row = tk.Frame(self, bg=C["card"], height=sc(42))
            row.pack(fill="x", padx=sc(9), pady=sc(3))
            row.pack_propagate(False)
            glyph = self.ICONS.get(key, "•")
            button = tk.Label(
                row, text=f"{glyph}   {title}", font=F(9, True),
                bg=C["card"], fg=C["muted"], anchor=anchor_start(),
                padx=sc(12), cursor="hand2", takefocus=True,
                highlightthickness=1, highlightbackground=C["card"],
                highlightcolor=C["accent"],
            )
            button.pack(fill="both", expand=True)
            for sequence in ("<Button-1>", "<Return>", "<space>"):
                button.bind(sequence, lambda _e, value=key: var.set(value))
            button.bind("<Enter>", lambda _e, b=button, value=key: b.configure(
                bg=C["hover"] if var.get() != value else blend(C["accent"], C["card"], 0.18)
            ))
            button.bind("<Leave>", lambda _e: self.draw())
            self.btns.append((button, key))
            self.labels[key] = (button, glyph, title)
        var.trace_add("write", lambda *_: self.draw())
        self.draw()

    def set_compact(self, compact):
        self.compact = bool(compact)
        for key, (button, glyph, title) in self.labels.items():
            button.configure(text=glyph if self.compact else f"{glyph}   {title}",
                             anchor="center" if self.compact else anchor_start(),
                             padx=sc(4 if self.compact else 12))

    def draw(self):
        for button, key in self.btns:
            selected = self.var.get() == key
            bg = blend(C["accent"], C["card"], 0.18) if selected else C["card"]
            fg = C["accent"] if selected else C["muted"]
            button.configure(bg=bg, fg=fg,
                             highlightbackground=C["accent"] if selected else C["card"])


class Stepper(tk.Frame):
    def __init__(self, parent, var, lo, hi, step=1, width=5):
        super().__init__(parent, bg=C["input"], highlightthickness=1,
                         highlightbackground=C["border"], highlightcolor=C["accent"])
        self.var, self.lo, self.hi, self.step = var, lo, hi, step

        def mk(txt, d):
            b = tk.Label(self, text=txt, font=F(12, True), fg=C["muted"], bg=C["input"],
                         width=2, cursor="hand2")
            b.bind("<Button-1>", lambda e: self.bump(d * step))
            b.bind("<Enter>", lambda e: b.config(fg=C["accent"]))
            b.bind("<Leave>", lambda e: b.config(fg=C["muted"]))
            return b

        mk("−", -1).pack(side="left")
        self.ent = tk.Entry(self, textvariable=var, width=width, justify="center",
                            relief="flat", bd=0, font=F(10, True), bg=C["input"],
                            fg=C["text"], insertbackground=C["text"], highlightthickness=0)
        self.ent.pack(side="left", padx=sc(2), pady=sc(5))
        mk("+", 1).pack(side="left")
        self.ent.bind("<MouseWheel>", lambda e: self.bump(step if e.delta > 0 else -step))

    def bump(self, d):
        try:
            v = int(self.var.get())
        except Exception:
            v = self.lo
        self.var.set(max(self.lo, min(self.hi, v + d)))

def text_entry(parent, var, width=24):
    return tk.Entry(parent, textvariable=var, width=width, font=F(10),
                    bg=C["input"], fg=C["text"], insertbackground=C["text"],
                    relief="flat", bd=sc(5), highlightthickness=1,
                    highlightbackground=C["border"], highlightcolor=C["accent"],
                    justify="right" if is_rtl() else "left")

class Bar(tk.Canvas):
    def __init__(self, parent, height=8):
        super().__init__(parent, height=sc(height), bg=parent.cget("bg"),
                         highlightthickness=0)
        self.frac, self.color = 0.0, C["accent"]
        self.bind("<Configure>", lambda e: self.draw())

    def set(self, frac, color=None):
        new = max(0.0, min(1.0, frac))
        new_color = color or self.color
        if (new, new_color) != (self.frac, self.color):
            self.frac, self.color = new, new_color
            self.draw()

    def draw(self):
        try:
            self.delete("all")
            w, h = self.winfo_width(), self.winfo_height()
            if w < 4:
                return
            pill(self, 0, 0, w, h, C["track"])
            if self.frac > 0:
                fw = max(h, w * self.frac)
                if is_rtl():
                    pill(self, w - fw, 0, w, h, self.color)
                else:
                    pill(self, 0, 0, fw, h, self.color)
        except tk.TclError:
            pass

class KV(tk.Frame):
    """Rows of 'label ........ value'. Rebuilds only when the labels change."""

    def __init__(self, parent, bg):
        super().__init__(parent, bg=bg)
        self.bgc, self.keys, self.vals = bg, None, []

    def set(self, items):
        keys = [k for k, _ in items]
        if keys != self.keys:
            for w in self.winfo_children():
                w.destroy()
            self.vals = []
            for k, _ in items:
                r = tk.Frame(self, bg=self.bgc)
                r.pack(fill="x", pady=sc(2))
                a = L(r, k, 9, fg="muted", bg=self.bgc)
                v = tk.Label(r, font=F(10, True), fg=C["text"], bg=self.bgc)
                pair(a, v, is_rtl())
                self.vals.append(v)
            self.keys = keys
        for v, (_, val) in zip(self.vals, items):
            v.config(text=val)

def center_on(win, parent=None):
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    if parent is not None and _alive(parent):
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - h) // 3
    else:
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 3
    win.geometry(f"+{max(0, x)}+{max(0, y)}")

def dialog(parent, text, yes_no=False):
    """Themed replacement for messagebox."""
    res = {"v": False}
    d = tk.Toplevel(parent)
    d.configure(bg=C["bg"])
    d.title(APP_NAME)
    d.resizable(False, False)
    d.transient(parent)
    d.bind("<Escape>", lambda e: done(False))
    d.minsize(sc(340), 0)
    style_titlebar(d)
    tk.Frame(d, height=sc(3), bg=C["link"]).pack(fill="x")
    box = tk.Frame(d, bg=C["bg"])
    box.pack(fill="x", padx=sc(22), pady=sc(18))
    L(box, text, 11, bg="bg", px=320, ch=40).pack(fill="x")
    bf = tk.Frame(box, bg=C["bg"])
    bf.pack(fill="x", pady=(sc(16), 0))

    def done(v):
        res["v"] = v
        d.destroy()

    s = side_end()
    if yes_no:
        Btn(bf, tt("btn_yes"), lambda: done(True)).pack(side=s, padx=sc(4))
        Btn(bf, tt("btn_cancel"), lambda: done(False), kind="ghost").pack(side=s)
    else:
        Btn(bf, tt("btn_ok"), lambda: done(True)).pack(side=s)
    center_on(d, parent)
    try:
        d.grab_set()
    except Exception:
        pass
    parent.wait_window(d)
    return res["v"]

def srow(parent, text, ctl_factory):
    """Settings row: label at the start edge, control at the end edge."""
    if parent.winfo_children():
        tk.Frame(parent, height=1, bg=C["border"]).pack(fill="x")
    r = tk.Frame(parent, bg=C["card"])
    r.pack(fill="x")
    inner = tk.Frame(r, bg=C["card"])
    inner.pack(fill="x", padx=sc(14), pady=sc(9))
    L(inner, text, 10, bg="card").pack(side=side_start())
    ctl_factory(inner).pack(side=side_end())

def open_settings():
    global settings_win
    if _alive(settings_win):
        settings_win.deiconify()
        settings_win.lift()
        settings_win.focus_force()
        return

    pick_font()
    win = tk.Toplevel(root)
    settings_win = win
    win.title(tt("settings_title"))
    win.configure(bg=C["bg"])
    style_titlebar(win)
    host = viewport(win, C["bg"], sc, 660, 580)
    viewport_frame = host.master.master
    outer = tk.Frame(host, bg=C["bg"])
    outer.pack(fill="both", expand=True, padx=sc(16), pady=sc(14))
    settings_heading = tk.Frame(outer, bg=C["bg"])
    settings_heading.pack(fill="x", pady=(0, sc(12)))
    L(settings_heading, tt("settings_title"), 17, True, bg="bg").pack(anchor=anchor_start())
    L(settings_heading,
      "Personalize monitoring, appearance and alerts" if not is_rtl() else "تنظیمات پایش، ظاهر و هشدارها",
      9, fg="muted", bg="bg").pack(anchor=anchor_start(), pady=(sc(2), 0))
    bar = tk.Frame(outer, bg=C["card2"], padx=sc(4), pady=sc(4),
                   highlightthickness=1, highlightbackground=C["border"])
    bar.pack(fill="x")
    body = tk.Frame(outer, bg=C["bg"])
    body.pack(fill="both", expand=True, pady=(sc(12), 0))
    body.grid_rowconfigure(0, weight=1)
    body.grid_columnconfigure(0, weight=1)
    pages = [tk.Frame(body, bg=C["bg"]) for _ in range(4)]
    for p in pages:
        p.grid(row=0, column=0, sticky="nsew")
    pg_general, pg_tip, pg_alerts, pg_health = pages

    v_lang = tk.StringVar(value=cfg["lang"])
    v_theme = tk.StringVar(value=cfg["theme"])
    v_unit = tk.StringVar(value=cfg["unit"])
    v_interval = tk.IntVar(value=cfg["interval"])
    v_auto = tk.BooleanVar(value=cfg["autostart"])
    v_warm = tk.IntVar(value=cfg["color_warm"])
    v_hot = tk.IntVar(value=cfg["color_hot"])
    tip_vars = {k: tk.BooleanVar(value=v) for k, v in cfg["tip"].items()}
    a = cfg["alerts"]
    v_a_on = tk.BooleanVar(value=a["enabled"])
    v_a_cpu = tk.IntVar(value=a["cpu_limit"])
    v_a_gpu = tk.IntVar(value=a["gpu_limit"])
    v_a_ram = tk.IntVar(value=a["ram_limit"])
    v_a_sec = tk.IntVar(value=a["seconds"])
    v_a_cool = tk.IntVar(value=a["cooldown_min"])
    v_a_thr = tk.BooleanVar(value=a["throttle"])
    v_h_on = tk.BooleanVar(value=cfg["health"]["enabled"])

    def toggle_row(parent, text, var):
        srow(parent, text, lambda p: Toggle(p, var))

    def step_row(parent, key, var, lo, hi, step=1):
        srow(parent, tt(key), lambda p: Stepper(p, var, lo, hi, step))

    co, ci = card(pg_general, pad=0)
    co.pack(fill="x")
    srow(ci, tt("lang_label"), lambda p: Segmented(
        p, [("English", "en"), (fa_text("فارسی"), "fa")], v_lang))
    srow(ci, tt("theme_label"), lambda p: Segmented(
        p, [(rtl(tt("theme_dark")), "dark"), (rtl(tt("theme_light")), "light"),
            (rtl(tt("theme_auto")), "auto")], v_theme))
    srow(ci, tt("unit_label"), lambda p: Segmented(
        p, [("°C", "C"), ("°F", "F")], v_unit))
    step_row(ci, "interval_label", v_interval, 1, 10)
    step_row(ci, "warm_label", v_warm, 30, 100, 5)
    step_row(ci, "hot_label", v_hot, 40, 120, 5)
    toggle_row(ci, tt("autostart"), v_auto)

    L(pg_tip, tt("tip_hint"), 9, fg="muted", px=520, ch=64).pack(fill="x", pady=(0, sc(8)))
    co, ci = card(pg_tip, pad=0)
    co.pack(fill="x")
    toggle_row(ci, tt("tip_name"), tip_vars["name"])

    cols = tk.Frame(pg_tip, bg=C["bg"])
    cols.pack(fill="x", pady=(sc(10), 0))
    cols.columnconfigure((0, 1), weight=1, uniform="c")
    groups = [("CPU", ("cpu_load", "cpu_power", "cpu_clock", "cpu_ram", "cpu_fans")),
              ("GPU", ("gpu_load", "gpu_power", "gpu_clock",
                       "gpu_hotspot", "gpu_vram", "gpu_fan"))]
    for idx, (tag, keys) in enumerate(groups):
        c_ = (1 - idx) if is_rtl() else idx
        co, ci = card(cols, pad=0)
        co.grid(row=0, column=c_, sticky="nsew",
                padx=(0, sc(5)) if c_ == 0 else (sc(5), 0))
        head = tk.Frame(ci, bg=C["card"])
        head.pack(fill="x", padx=sc(14), pady=(sc(10), sc(2)))
        chip(head, tag).pack(side=side_start())
        for k in keys:
            toggle_row(ci, tt("tip_" + k), tip_vars[k])

    L(pg_tip, tt("fan_names_title"), 9, True, fg="muted").pack(
        fill="x", pady=(sc(12), sc(4)))
    co, ci = card(pg_tip, pad=0)
    co.pack(fill="x")
    d0, _ = snapshot()
    detected = sorted(set([n for n, _ in (d0["rpms"] if d0 else [])]) | set(cfg["fan_names"]))
    fan_vars = {}
    if not detected:
        L(ci, tt("fan_names_none"), 9, fg="muted", bg="card").pack(
            fill="x", padx=sc(14), pady=sc(10))
    for n in detected:
        fan_vars[n] = tk.StringVar(value=cfg["fan_names"].get(n, ""))
        srow(ci, n, lambda p, n=n: text_entry(p, fan_vars[n]))

    co, ci = card(pg_alerts, pad=0)
    co.pack(fill="x")
    toggle_row(ci, tt("alerts_enable"), v_a_on)
    step_row(ci, "alert_cpu_limit", v_a_cpu, 50, 110)
    step_row(ci, "alert_gpu_limit", v_a_gpu, 50, 110)
    step_row(ci, "alert_ram_limit", v_a_ram, 50, 99)
    step_row(ci, "alert_seconds", v_a_sec, 5, 600, 5)
    step_row(ci, "alert_cooldown", v_a_cool, 1, 120)
    toggle_row(ci, tt("alert_throttle"), v_a_thr)

    co, ci = card(pg_health, pad=0)
    co.pack(fill="x")
    toggle_row(ci, tt("health_enable"), v_h_on)
    rows_n, days_n = history_stats(read_history())
    co2, ci2 = card(pg_health, pad=14)
    co2.pack(fill="x", pady=(sc(10), 0))
    info = L(ci2, tt("health_info", rows=rows_n, days=days_n), 11, True, bg="card")
    info.pack(fill="x")
    L(ci2, tt("health_expl", d=HEALTH_MIN_DAYS), 9, fg="muted", bg="card",
      px=480, ch=60).pack(fill="x", pady=(sc(6), 0))

    def do_clear():
        if dialog(win, tt("confirm_clear"), yes_no=True):
            clear_history()
            settext(info, tt("health_info", rows=0, days=0))

    bw = tk.Frame(pg_health, bg=C["bg"])
    bw.pack(fill="x", pady=(sc(10), 0))
    Btn(bw, tt("btn_clear"), do_clear, kind="danger").pack(side=side_start())

    tabs = [("tab_general", pg_general), ("tab_tooltip", pg_tip),
            ("tab_alerts", pg_alerts), ("tab_health", pg_health)]
    tbtns = []

    def show(i):
        tabs[i][1].tkraise()
        for j, b in enumerate(tbtns):
            b.config(bg=C["accent"] if j == i else C["track"],
                     fg=C["on_accent"] if j == i else C["muted"])

    for i, (key, _) in enumerate(tabs):
        c_ = (len(tabs) - 1 - i) if is_rtl() else i
        bar.columnconfigure(c_, weight=1, uniform="t")
        b = tk.Label(bar, text=rtl(tt(key)), font=F(10, True), pady=sc(6), cursor="hand2")
        b.grid(row=0, column=c_, sticky="ew", padx=sc(1))
        b.configure(takefocus=True, highlightthickness=1, highlightbackground=C["track"], highlightcolor=C["link"])
        for key in ("<Button-1>", "<Return>", "<space>"):
            b.bind(key, lambda e, i=i: show(i))
        tbtns.append(b)
    show(0)

    def save():
        def gi(v, default):
            try:
                return int(v.get())
            except Exception:
                return default

        old_lang, old_theme, old_auto = cfg["lang"], cfg["theme"], cfg["autostart"]
        cfg["lang"] = v_lang.get()
        cfg["theme"] = v_theme.get()
        cfg["unit"] = v_unit.get()
        cfg["interval"] = max(1, min(10, gi(v_interval, 2)))
        warm = max(20, gi(v_warm, 60))
        cfg["color_warm"] = warm
        cfg["color_hot"] = max(warm + 1, gi(v_hot, 80))
        for k, v in tip_vars.items():
            cfg["tip"][k] = bool(v.get())
        cfg["fan_names"] = {n: v.get().strip() for n, v in fan_vars.items() if v.get().strip()}
        al_ = cfg["alerts"]
        al_["enabled"] = bool(v_a_on.get())
        al_["cpu_limit"] = gi(v_a_cpu, 90)
        al_["gpu_limit"] = gi(v_a_gpu, 85)
        al_["ram_limit"] = max(50, min(99, gi(v_a_ram, 90)))
        al_["seconds"] = max(5, gi(v_a_sec, 30))
        al_["cooldown_min"] = max(1, gi(v_a_cool, 5))
        al_["throttle"] = bool(v_a_thr.get())
        cfg["health"]["enabled"] = bool(v_h_on.get())

        want = bool(v_auto.get())
        if want != old_auto:
            if set_autostart(want):
                cfg["autostart"] = want
            else:
                dialog(win, tt("autostart_fail"))
        save_config()
        changed = old_lang != cfg["lang"] or old_theme != cfg["theme"]
        win.destroy()
        if changed:
            ui_q.put("theme")

    bf = tk.Frame(win, bg=C["bg"])
    bf.pack(side="bottom", before=viewport_frame, fill="x", padx=sc(12), pady=sc(10))
    Btn(bf, tt("btn_save"), save).pack(side=side_end(), padx=sc(4))
    Btn(bf, tt("btn_cancel"), win.destroy, kind="ghost").pack(side=side_end())
    win.update_idletasks()
    width = min(max(sc(560), host.winfo_reqwidth()+sc(22)), win.winfo_screenwidth()-32)
    height = min(host.winfo_reqheight()+bf.winfo_reqheight()+sc(44), win.winfo_screenheight()-90)
    win.geometry(f"{width}x{height}+{(win.winfo_screenwidth()-width)//2}+{(win.winfo_screenheight()-height)//3}")

def draw_chart(cv, points, span=600.0):
    cv.delete("all")
    W, H = cv.winfo_width(), cv.winfo_height()
    if W < 80 or H < 60:
        return
    Lm, Rm, Tm, Bm = sc(38), sc(10), sc(10), sc(22)
    w, h = W - Lm - Rm, H - Tm - Bm
    now, span = time.time(), max(60.0, float(span))
    pts = [p for p in points if now - p[0] <= span]
    vals = [conv(v) for p in pts for v in (p[1], p[2]) if v is not None]
    if not vals:
        cv.create_text(W / 2, H / 2, text=rtl(tt("no_data_yet")), fill=C["muted"], font=F(10))
        return
    lo = math.floor((min(vals) - 4) / 10) * 10
    hi = math.ceil((max(vals) + 4) / 10) * 10
    if hi - lo < 20:
        hi = lo + 20

    def X(t_):
        return Lm + (t_ - (now - span)) / span * w

    def Y(v_):
        return Tm + (hi - v_) / (hi - lo) * h

    step = max(10, math.ceil((hi-lo)/60)*10)
    v = lo
    while v <= hi:
        y = Y(v)
        cv.create_line(Lm, y, Lm + w, y, fill=C["grid"])
        cv.create_text(Lm - sc(6), y, text=f"{v:.0f}", anchor="e", font=F(8), fill=C["muted"])
        v += step
    for tick in range(5, -1, -1):
        x = X(now - span * tick / 5)
        cv.create_line(x, Tm, x, Tm+h, dash=(2, 5), fill=C["grid"])
        elapsed = span * tick / 5
        if tick == 0:
            label = rtl(tt("now"))
        elif span >= 86400:
            label = f"-{max(1, int(round(elapsed / 86400)))}d"
        elif span >= 3600:
            label = f"-{max(1, int(round(elapsed / 3600)))}h"
        else:
            label = f"-{max(1, int(round(elapsed / 60)))}m"
        cv.create_text(x, H - sc(10), text=label, font=F(8), fill=C["muted"],
                       anchor="e" if tick == 0 else "center")
    for idx, color in ((1, C["cpu"]), (2, C["gpu"])):
        seg, last = [], None

        def flush():
            if len(seg) >= 4:
                area = list(seg) + [seg[-2], Tm + h, seg[0], Tm + h]
                cv.create_polygon(
                    *area, fill=blend(color, C["card"], 0.13),
                    outline="", smooth=True,
                )
                cv.create_line(
                    *seg, fill=color, width=sc(2.5), smooth=True,
                    splinesteps=18, capstyle="round", joinstyle="round",
                )

        for point in pts:
            val = point[idx]
            if val is None:
                flush()
                seg = []
            else:
                last = (X(point[0]), Y(conv(val)))
                seg += [last[0], last[1]]
        flush()
        if last:
            r = sc(4)
            cv.create_oval(
                last[0]-r, last[1]-r, last[0]+r, last[1]+r,
                fill=color, outline=C["card"], width=sc(2),
            )


def render_health(body, res=None):
    for w in body.winfo_children():
        w.destroy()
    if not cfg["health"]["enabled"]:
        L(body, tt("health_off"), 9, fg="muted", bg="card", px=640, ch=80).pack(fill="x")
        return
    if res is None:
        res = compute_health(read_history())
    for key, name in (("cpu", "CPU"), ("gpu", "GPU")):
        r = res[key]
        row = tk.Frame(body, bg=C["card"])
        row.pack(fill="x", pady=sc(5))
        head = tk.Frame(row, bg=C["card"])
        head.pack(fill="x")
        chip(head, name, color=key).pack(side=side_start())
        bar = Bar(row, 8)
        if r["status"] == "ok":
            s = r["score"]
            color = C["good"] if s >= 85 else (C["warn"] if s >= 60 else C["bad"])
            verdict = tt("health_good") if s >= 85 else (
                tt("health_warn") if s >= 60 else tt("health_bad"))
            sf = tk.Frame(head, bg=C["card"])
            sf.pack(side=side_end())
            tk.Label(sf, text=str(s), font=F(15, True), fg=color, bg=C["card"]).pack(
                side=side_start())
            L(sf, tt("outof"), 9, fg="muted", bg="card").pack(side=side_start(), padx=sc(4))
            bar.pack(fill="x", pady=(sc(4), sc(4)))
            bar.set(s / 100.0, color)
            L(row, verdict, 9, True, fg=color, bg="card", px=640, ch=80).pack(fill="x")
            L(row, tt("health_detail", base=fmt_t(r["base"]), rec=fmt_t(r["rec"])),
              9, fg="muted", bg="card").pack(fill="x")
        elif r["status"] == "collecting":
            pct = int(r["progress"] * 100)
            bar.pack(fill="x", pady=(sc(6), sc(4)))
            bar.set(r["progress"], C["accent"])
            L(row, tt("health_collecting", pct=pct, days=HEALTH_MIN_DAYS), 9,
              fg="muted", bg="card", px=640, ch=80).pack(fill="x")
        else:
            L(row, tt("health_nodata"), 9, fg="muted", bg="card").pack(
                fill="x", pady=(sc(4), 0))
    L(body, tt("health_note"), 8, fg="muted", bg="card", px=640, ch=90).pack(
        fill="x", pady=(sc(6), 0))

def short(name, n=32):
    return name if len(name) <= n else name[:n - 1] + "…"

def fmt_gb(v):
    return f"{v:.1f} GB" if v < 1000 else f"{v / 1024:.2f} TB"

def fmt_rate(b):
    if b is None:
        return "--"
    for unit in ("B/s", "KB/s", "MB/s"):
        if b < 1024:
            return f"{b:.0f} {unit}" if unit == "B/s" else f"{b:.1f} {unit}"
        b /= 1024.0
    return f"{b:.2f} GB/s"

def fmt_uptime(s):
    d, h, m = int(s // 86400), int(s % 86400 // 3600), int(s % 3600 // 60)
    return (f"{d}d " if d else "") + f"{h}h {m}m"

def usage_color(p):
    return C["good"] if p < 70 else (C["warn"] if p < 85 else C["bad"])

class BarList(tk.Frame):
    """Rows of 'label ..... text' with a thin bar under each. Rebuilds only if labels change."""

    def __init__(self, parent, bg):
        super().__init__(parent, bg=bg)
        self.bgc, self.keys, self.rows = bg, None, []

    def set(self, items):
        keys = [i[0] for i in items]
        if keys != self.keys:
            for w in self.winfo_children():
                w.destroy()
            self.rows = []
            for label, _, _, _ in items:
                r = tk.Frame(self, bg=self.bgc)
                r.pack(fill="x", pady=sc(4))
                top = tk.Frame(r, bg=self.bgc)
                top.pack(fill="x")
                a = tk.Label(top, text=label, font=F(9, True), bg=self.bgc, fg=C["text"])
                v = tk.Label(top, font=F(9), fg=C["muted"], bg=self.bgc)
                pair(a, v, is_rtl())
                b = Bar(r, 6)
                b.pack(fill="x", pady=(sc(3), 0))
                self.rows.append((v, b))
            self.keys = keys
        for (v, b), (_, text, frac, color) in zip(self.rows, items):
            v.config(text=text)
            b.set(frac, color)

def refresh_live_accent():
    """Recolor existing windows, preserving all UI and monitoring state."""
    old = dict(C)
    apply_theme()
    if old.get("accent") == C["accent"]:
        return
    changes = accent_replacements(old, C, blend)
    configure_ttk_styles(ttk.Style(root), C, F, sc)
    ttk.Style(root).map("Slim.Vertical.TScrollbar", background=[
        ("pressed", C["accent"]), ("active", C["muted"]),
    ])
    for widget in retint_widget_tree(root, changes):
        if isinstance(widget, (Toggle, Segmented, SidebarNav)):
            widget.draw()
        elif isinstance(widget, Bar):
            widget.color = changes.get(widget.color.lower(), widget.color)
            widget.draw()
        elif isinstance(widget, NetworkChart):
            widget.draw()


def parse_geo(s):
    m = re.match(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", s or "")
    return tuple(int(x) for x in m.groups()) if m else None

def open_monitor():
    global monitor_win
    if _alive(monitor_win):
        monitor_win.deiconify()
        monitor_win.lift()
        monitor_win.focus_force()
        return

    pick_font()
    win = tk.Toplevel(root)
    monitor_win = win
    win.title(tt("monitor_title"))
    win.configure(bg=C["bg"])

        # Ultra-thin modern scrollbar
    style = ttk.Style(win)
    configure_ttk_styles(style, C, F, sc)

    style.layout("Slim.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {
            "sticky": "ns",
            "children": [
                ("Vertical.Scrollbar.thumb", {
                    "expand": "1",
                    "sticky": "nswe"
                })
            ]
        })
    ])

    style.configure(
        "Slim.Vertical.TScrollbar",
        background=C["border"],
        troughcolor=C["bg"],
        bordercolor=C["bg"],
        lightcolor=C["border"],
        darkcolor=C["border"],
        arrowsize=sc(5),
        width=sc(5),
        borderwidth=0,
        relief="flat",
        gripcount=0,
    )

    style.map(
        "Slim.Vertical.TScrollbar",
        background=[
            ("pressed", C["accent"]),
            ("active", C["muted"]),
        ],
    )
    win.minsize(sc(480), sc(430))
    style_titlebar(win)

    wrap = tk.Frame(win, bg=C["bg"])
    wrap.pack(fill="both", expand=True, padx=sc(16), pady=sc(14))

    hd = tk.Frame(wrap, bg=C["card"], highlightthickness=1,
                  highlightbackground=C["border"])
    hd.pack(fill="x", pady=(0, sc(10)))
    hd_inner = tk.Frame(hd, bg=C["card"])
    hd_inner.pack(fill="x", padx=sc(16), pady=sc(12))
    drawer_width = sc(258)
    drawer_state = {"open": False, "job": None, "progress": 0.0}

    menu_button = tk.Label(
        hd_inner, text="☰", font=F(17, True), fg=C["text"],
        bg=C["card2"], width=3, pady=sc(5), cursor="hand2",
        highlightthickness=1, highlightbackground=C["border"],
        highlightcolor=C["accent"], takefocus=True,
    )
    menu_button.pack(side=side_start(), padx=(sc(12), 0) if is_rtl() else (0, sc(12)))
    title_block = tk.Frame(hd_inner, bg=C["card"])
    title_block.pack(side=side_start(), fill="x", expand=True)
    header_brand = L(title_block, "TempMonitor", 9, True, fg="muted", bg="card")
    header_brand.pack(fill="x")
    header_page = L(title_block, tt("tab_overview"), 17, True, bg="card")
    header_page.pack(fill="x", pady=(sc(1), 0))
    title_block.bind("<Configure>", lambda e: header_page.configure(
        wraplength=max(1, e.width-sc(4))))
    status_pill = tk.Label(
        hd_inner, text="●  " + rtl(tt("no_data_yet")), fg=C["muted"],
        bg=C["card2"], wraplength=sc(146), font=F(9, True),
        padx=sc(13), pady=sc(7), highlightthickness=1,
        highlightbackground=C["border"],
    )
    status_pill.pack(side=side_end(), before=title_block, padx=(0, sc(8)) if is_rtl() else (sc(8), 0))

    v_tab = tk.StringVar(value="overview")
    shell = tk.Frame(wrap, bg=C["bg"])
    shell.pack(fill="both", expand=True)

    # The content always owns the full shell. Navigation is an overlay drawer,
    # not a permanently reserved sidebar column.
    body = tk.Frame(shell, bg=C["bg"])
    body.pack(fill="both", expand=True)
    body.grid_rowconfigure(0, weight=1)
    body.grid_columnconfigure(0, weight=1)

    backdrop = tk.Frame(shell, bg=blend(C["shadow"], C["bg"], 0.48))
    backdrop.place_forget()

    tabrow = tk.Frame(
        shell, name="navigation_drawer", bg=C["card"], width=drawer_width,
        highlightthickness=1, highlightbackground=C["border"],
    )
    tabrow.place_forget()
    tabrow.pack_propagate(False)

    # All navigation and application commands share a scrollable surface so
    # every action stays reachable at minimum size and high DPI.
    drawer_scroll = ttk.Scrollbar(tabrow, orient="vertical",
                                  style="Slim.Vertical.TScrollbar")
    drawer_scroll.pack(side=side_end(), fill="y")
    drawer_canvas = tk.Canvas(tabrow, name="navigation_scroll", bg=C["card"],
                              bd=0, highlightthickness=0,
                              yscrollcommand=drawer_scroll.set)
    drawer_canvas.pack(side=side_start(), fill="both", expand=True)
    drawer_scroll.configure(command=drawer_canvas.yview)
    drawer_content = tk.Frame(drawer_canvas, bg=C["card"])
    drawer_window = drawer_canvas.create_window(0, 0, window=drawer_content, anchor="nw")

    def fit_drawer(event=None):
        if event is not None and event.widget is drawer_canvas:
            drawer_canvas.itemconfigure(drawer_window, width=event.width)
        bounds = drawer_canvas.bbox("all")
        if bounds:
            drawer_canvas.configure(scrollregion=bounds)

    drawer_canvas.bind("<Configure>", fit_drawer)
    drawer_content.bind("<Configure>", fit_drawer)

    def reveal_drawer_item(event):
        # Keyboard users can reach actions that start below the viewport.
        if not drawer_state["open"]:
            return
        ensure_visible(drawer_canvas, drawer_content, event.widget)

    brand = tk.Frame(drawer_content, bg=C["card"])
    brand.pack(fill="x", padx=sc(16), pady=(sc(18), sc(20)))
    brand_mark = tk.Canvas(
        brand, width=sc(36), height=sc(36),
        bg=blend(C["accent"], C["card"], 0.20), highlightthickness=0,
    )
    brand_mark.pack(side=side_start(), padx=(0, sc(9)))
    brand_mark.create_line(
        *[sc(i) for i in (4,18,10,18,15,7,21,27,25,15,30,18)],
        width=sc(2), fill=C["accent"], joinstyle="round", capstyle="round",
    )
    brand_copy = tk.Frame(brand, bg=C["card"])
    brand_copy.pack(side=side_start(), fill="x", expand=True)
    L(brand_copy, "TempMonitor", 12, True, bg="card").pack(anchor=anchor_start())
    L(brand_copy, "PREMIUM CONTROL CENTER", 7, fg="muted", bg="card").pack(anchor=anchor_start())

    nav_label = L(
        drawer_content, "WORKSPACE" if not is_rtl() else "فضای کاری",
        8, True, fg="muted", bg="card",
    )
    nav_label.pack(fill="x", padx=sc(16), pady=(0, sc(9)), anchor=anchor_start())
    nav = SidebarNav(drawer_content, [
        (rtl(tt("tab_overview")), "overview"),
        (rtl(tt("tab_system")), "system"),
        ("Health Center" if not is_rtl() else "مرکز سلامت", "health"),
        (rtl(tt("tab_sensors")), "sensors"),
        (rtl("پردازش‌ها") if is_rtl() else "Processes", "process"),
        (rtl("کنترل فن") if is_rtl() else "Fan Curve", "fan_curve"),
    ], v_tab)
    nav.pack(fill="x")
    for nav_button, _ in nav.btns:
        nav_button.bind("<FocusIn>", reveal_drawer_item, add="+")

    sidebar_bottom = tk.Frame(drawer_content, bg=C["card"])
    sidebar_bottom.pack(fill="x", padx=sc(15), pady=(sc(12), sc(16)))
    tk.Frame(sidebar_bottom, bg=C["border"], height=1).pack(fill="x", pady=(0, sc(11)))
    L(sidebar_bottom, "Ctrl + M  ·  Menu" if not is_rtl() else "میانبر Ctrl + M",
      8, True, fg="muted", bg="card").pack(anchor=anchor_start())
    L(sidebar_bottom, "Ctrl + 1–5  ·  Navigate" if not is_rtl() else "میانبر Ctrl + 1–5",
      7, fg="muted", bg="card").pack(anchor=anchor_start(), pady=(sc(4), 0))

    def _drawer_target(opened):
        return 1.0 if opened else 0.0

    def close_drawer():
        if drawer_state["job"] is not None:
            try:
                win.after_cancel(drawer_state["job"])
            except tk.TclError:
                pass
            drawer_state["job"] = None
        drawer_state["open"] = False
        drawer_state["progress"] = 0.0
        focused = win.focus_get()
        if focused is not None and str(focused).startswith(str(tabrow) + "."):
            menu_button.focus_set()
        tabrow.place_forget()
        backdrop.place_forget()
        menu_button.configure(text="☰", fg=C["text"], bg=C["card2"])

    def _animate_drawer(opened):
        if drawer_state["job"] is not None:
            try:
                win.after_cancel(drawer_state["job"])
            except tk.TclError:
                pass
            drawer_state["job"] = None
        if opened and not drawer_state["open"]:
            drawer_canvas.yview_moveto(0)
        drawer_state["open"] = bool(opened)
        target = _drawer_target(opened)
        shell_width = max(1, shell.winfo_width())
        width = min(drawer_width, max(sc(210), shell_width - sc(36)))
        tabrow.configure(width=width)
        backdrop.place(x=0, y=0, relwidth=1, relheight=1)
        backdrop.lift()
        tabrow.place(y=0, width=width, relheight=1)
        tabrow.lift()
        menu_button.lift()
        menu_button.configure(text="×" if opened else "☰", fg=C["accent"] if opened else C["text"])

        def frame():
            current = drawer_state["progress"]
            delta = target - current
            if abs(delta) < 0.06:
                current = target
            else:
                current += delta * 0.38
            drawer_state["progress"] = current
            current_width = max(1, shell.winfo_width())
            updated_width = min(drawer_width, max(sc(210), current_width-sc(36)))
            x = int((-updated_width + updated_width * current) if not is_rtl()
                    else (current_width - updated_width * current))
            tabrow.place_configure(x=x, y=0, width=updated_width, relheight=1)
            if current != target:
                drawer_state["job"] = win.after(12, frame)
            else:
                drawer_state["job"] = None
                if not opened:
                    close_drawer()
                else:
                    selected = next((b for b, k in nav.btns if k == v_tab.get()), None)
                    if selected:
                        selected.focus_set()

        frame()

    def request_close_drawer():
        if drawer_state["open"]:
            _animate_drawer(False)
        else:
            close_drawer()

    def toggle_drawer():
        _animate_drawer(not drawer_state["open"])

    def drawer_keys(event):
        if drawer_state["open"]:
            request_close_drawer()
            menu_button.focus_set()
            return "break"
        return None

    menu_button.bind("<Button-1>", lambda _e: toggle_drawer())
    menu_button.bind("<Return>", lambda _e: toggle_drawer())
    menu_button.bind("<space>", lambda _e: toggle_drawer())
    menu_button.bind("<Enter>", lambda _e: menu_button.configure(bg=C["hover"]))
    menu_button.bind("<Leave>", lambda _e: menu_button.configure(bg=C["card2"]))
    backdrop.bind("<Button-1>", lambda _e: request_close_drawer())
    win.bind("<Escape>", drawer_keys)
    win.bind("<Control-m>", lambda _e: toggle_drawer())

    def on_shell_resize(event=None):
        if drawer_state["open"] and drawer_state["job"] is None:
            width = min(drawer_width, max(sc(210), shell.winfo_width() - sc(36)))
            tabrow.configure(width=width)
            x = 0 if not is_rtl() else max(0, shell.winfo_width() - width)
            tabrow.place_configure(x=x, width=width)

    shell.bind("<Configure>", on_shell_resize, add="+")

    def save_geo():
        if geo_job["id"] is not None:
            win.after_cancel(geo_job["id"])
        geo_job["id"] = None
        try:
            if win.state() == "normal":
                g = win.geometry()
                if parse_geo(g) and cfg.get("monitor_geometry") != g:
                    cfg["monitor_geometry"] = g
                    save_config()
        except tk.TclError:
            pass

    fan_animation = {"after_id": None, "rpm": None, "angle": 0.0, "canvas": None, "active": False}

    refresh_job = {"id": None}
    geo_job = {"id": None}

    def cancel_jobs(event):
        if event.widget is not win:
            return
        for owner, key in ((drawer_state, "job"), (fan_animation, "after_id"),
                           (refresh_job, "id"), (geo_job, "id")):
            if owner[key] is not None:
                try:
                    win.after_cancel(owner[key])
                except tk.TclError:
                    pass
                owner[key] = None

    win.bind("<Destroy>", cancel_jobs, add="+")

    def close():
        save_geo()
        win.destroy()

    # Commands dismiss the drawer first. Close retains its previous behavior:
    # close the monitor window, not the tray application or monitoring workers.
    def run_drawer_action(command):
        close_drawer()
        command()

    action_group = tk.Frame(drawer_content, name="application_actions", bg=C["card"])
    action_group.pack(before=sidebar_bottom, fill="x", padx=sc(15), pady=(sc(10), 0))
    tk.Frame(action_group, bg=C["border"], height=1).pack(fill="x", pady=(0, sc(10)))
    L(action_group, "APPLICATION" if not is_rtl() else "برنامه",
      8, True, fg="muted", bg="card").pack(anchor=anchor_start(), pady=(0, sc(6)))
    for title, command in (
        (tt("btn_settings"), open_settings),
        ("Customize" if not is_rtl() else "شخصی‌سازی", lambda: open_dashboard_customizer()),
        (tt("btn_close"), close),
    ):
        action = Btn(action_group, title, lambda fn=command: run_drawer_action(fn), kind="ghost")
        action.configure(anchor=anchor_start(), padx=sc(12))
        action.pack(fill="x", pady=(0, sc(5)))
        action.bind("<FocusIn>", reveal_drawer_item, add="+")

    ov = tk.Frame(body, bg=C["bg"])
    sy = tk.Frame(body, bg=C["bg"])
    se = tk.Frame(body, bg=C["bg"])
    pr = tk.Frame(body, bg=C["bg"])
    he = tk.Frame(body, bg=C["bg"])
    fc = tk.Frame(body, bg=C["bg"])

    ov.grid(row=0, column=0, sticky="nsew")
    sy.grid(row=0, column=0, sticky="nsew")
    se.grid(row=0, column=0, sticky="nsew")
    pr.grid(row=0, column=0, sticky="nsew")
    he.grid(row=0, column=0, sticky="nsew")
    fc.grid(row=0, column=0, sticky="nsew")

    def make_scrollable_tab(parent):
        """Return a width-responsive content frame inside a vertical viewport."""
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        canvas_widget = tk.Canvas(
            parent,
            bg=C["bg"],
            highlightthickness=0,
            borderwidth=0,
            yscrollincrement=sc(24),
        )
        scrollbar_widget = ttk.Scrollbar(
            parent,
            orient="vertical",
            command=canvas_widget.yview,
            style="Slim.Vertical.TScrollbar",
        )

        canvas_widget.configure(yscrollcommand=scrollbar_widget.set)
        canvas_widget.grid(row=0, column=0, sticky="nsew")
        scrollbar_widget.grid(row=0, column=1, sticky="ns")

        content_widget = tk.Frame(canvas_widget, bg=C["bg"])
        window_id = canvas_widget.create_window(
            (0, 0), window=content_widget, anchor="nw"
        )

        def update_region(_event=None):
            bounds = canvas_widget.bbox("all")
            if bounds:
                canvas_widget.configure(scrollregion=bounds)

        def resize_content(event):
            canvas_widget.itemconfigure(window_id, width=event.width)
            update_region()

        content_widget.bind("<Configure>", update_region)
        canvas_widget.bind("<Configure>", resize_content)
        return canvas_widget, content_widget

    sy_canvas, sy_content = make_scrollable_tab(sy)
    pr_canvas, pr_content = make_scrollable_tab(pr)
    he_canvas, he_content = make_scrollable_tab(he)
    fc_canvas, fc_content = make_scrollable_tab(fc)

    # Overview uses a scrollable viewport so every monitoring card remains
    # reachable when the monitor window is resized to a smaller height.
    ov.grid_rowconfigure(0, weight=1)
    ov.grid_columnconfigure(0, weight=1)

    ov_canvas = tk.Canvas(
        ov,
        bg=C["bg"],
        highlightthickness=0,
        borderwidth=0,
        relief="flat",
        yscrollincrement=sc(24),
    )

    ov_scrollbar = ttk.Scrollbar(
        ov,
        orient="vertical",
        command=ov_canvas.yview,
        style="Slim.Vertical.TScrollbar",
    )


    ov_canvas.configure(yscrollcommand=ov_scrollbar.set)

    ov_canvas.grid(row=0, column=0, sticky="nsew")
    ov_scrollbar.grid(row=0, column=1, sticky="ns")

    ov_content = tk.Frame(ov_canvas, bg=C["bg"])
    ov_content_window = ov_canvas.create_window(
        (0, 0), window=ov_content, anchor="nw"
    )

    def update_overview_scrollregion(_event=None):
        bbox = ov_canvas.bbox("all")
        if bbox:
            ov_canvas.configure(scrollregion=bbox)

    def resize_overview_content(event):
        # Match the embedded frame to the viewport width; this prevents
        # horizontal scrolling and keeps the cards responsive.
        ov_canvas.itemconfigure(ov_content_window, width=event.width)
        update_overview_scrollregion()

    ov_content.bind("<Configure>", update_overview_scrollregion)
    ov_canvas.bind("<Configure>", resize_overview_content)

    def overview_mousewheel(event):
        # Only consume wheel events while the pointer is over the Overview
        # canvas or one of its child widgets; other tabs keep their behavior.
        widget = win.winfo_containing(event.x_root, event.y_root)
        while widget is not None:
            if widget is ov_canvas or widget is ov_content:
                delta = getattr(event, "delta", 0)
                if delta:
                    step = -1 if delta > 0 else 1
                    ov_canvas.yview_scroll(step * max(1, abs(delta) // 120), "units")
                return "break"
            if widget is ov:
                return "break"
            try:
                widget = widget.master
            except AttributeError:
                break
        return None

    def overview_mousewheel_up(event):
        widget = win.winfo_containing(event.x_root, event.y_root)
        current = widget
        while current is not None:
            if current is ov_canvas or current is ov_content:
                ov_canvas.yview_scroll(-1, "units")
                return "break"
            if current is ov:
                return "break"
            current = getattr(current, "master", None)
        return None

    def overview_mousewheel_down(event):
        widget = win.winfo_containing(event.x_root, event.y_root)
        current = widget
        while current is not None:
            if current is ov_canvas or current is ov_content:
                ov_canvas.yview_scroll(1, "units")
                return "break"
            if current is ov:
                return "break"
            current = getattr(current, "master", None)
        return None

    # Toplevel bindings cover wheel events over nested Tk widgets without
    # installing application-wide bind_all handlers.
    win.bind("<MouseWheel>", overview_mousewheel, add="+")
    win.bind("<Button-4>", overview_mousewheel_up, add="+")
    win.bind("<Button-5>", overview_mousewheel_down, add="+")

    scroll_targets = (
        (drawer_canvas, drawer_content),
        (sy_canvas, sy_content),
        (pr_canvas, pr_content),
        (he_canvas, he_content),
    )

    def scroll_active_tab(event, direction=None):
        widget = win.winfo_containing(event.x_root, event.y_root)
        for canvas_widget, content_widget in scroll_targets:
            current = widget
            while current is not None:
                if current is canvas_widget or current is content_widget:
                    if direction is None:
                        delta = getattr(event, "delta", 0)
                        if delta:
                            amount = max(1, abs(delta) // 120)
                            canvas_widget.yview_scroll(
                                (-1 if delta > 0 else 1) * amount, "units"
                            )
                    else:
                        canvas_widget.yview_scroll(direction, "units")
                    return "break"
                current = getattr(current, "master", None)
        return None

    win.bind("<MouseWheel>", scroll_active_tab, add="+")
    win.bind("<Button-4>", lambda e: scroll_active_tab(e, -1), add="+")
    win.bind("<Button-5>", lambda e: scroll_active_tab(e, 1), add="+")


    sensor_update = build_sensor_explorer(
        se,
        C=C,
        F=F,
        sc=sc,
        tt=tt,
        rtl=rtl,
        is_rtl=is_rtl,
        cfg=cfg,
        conv=conv,
        side_start=side_start,
        side_end=side_end,

    )

# new1.5
    process_update = build_process_monitor(
            pr_content,
            C=C,
            F=F,
            sc=sc,
            rtl=rtl,
            is_rtl=is_rtl,
            side_start=side_start,
            state=state,
            state_lock=state_lock,
        )

    # --- Fan curve editor: motherboard CPU/chassis outputs only ---
    fan_curve_cfg = cfg["fan_curve"]
    fan_enabled_var = tk.BooleanVar(value=fan_curve_cfg["enabled"])
    fan_source_var = tk.StringVar(value=fan_curve_cfg["source"])
    fan_point_vars = [
        (tk.StringVar(value=str(point[0])), tk.StringVar(value=str(point[1])))
        for point in fan_curve_cfg["points"]
    ]
    fan_target_vars = {}
    fan_target_box = tk.Frame(fc_content, bg=C["bg"])
    fan_target_box.pack(fill="x", pady=(sc(8), sc(12)))
    fan_status_label = L(fc_content, "Discovering compatible motherboard fan controls…", 9, fg="muted", bg="bg")
    fan_status_label.pack(fill="x", pady=(sc(4), sc(10)))
    fan_card, fan_body = card(fc_content, pad=16)
    fan_card.pack(fill="x", pady=(sc(4), sc(10)))
    L(fan_body, "CPU & Case Fan Curve" if not is_rtl() else "منحنی فن پردازنده و کیس",
      16, True, bg="card").pack(anchor=anchor_start())
    L(fan_body,
      "Controls only supported motherboard CPU/case fan headers. GPU fan controls are never selected or written. GPU temperature can still be used as a heat source."
      if not is_rtl() else
      "فقط خروجی فن پردازنده و کیس روی مادربرد کنترل می‌شود؛ فن کارت گرافیک هرگز تغییر نمی‌کند.",
      9, fg="muted", bg="card", px=760, ch=70).pack(fill="x", pady=(sc(6), sc(12)))
    fan_enable_row = tk.Frame(fan_body, bg=C["card"])
    fan_enable_row.pack(fill="x", pady=(sc(4), 0))
    L(fan_enable_row, "Enable automatic fan curve" if not is_rtl() else "فعال‌سازی کنترل خودکار فن",
      10, True, bg="card").pack(side=side_start())
    Toggle(fan_enable_row, fan_enabled_var).pack(side=side_end())
    L(fan_body, "Temperature source" if not is_rtl() else "منبع دما",
      10, True, bg="card").pack(anchor=anchor_start(), pady=(sc(12), sc(5)))
    source_options = [
        (("CPU", "cpu"), ("GPU temperature", "gpu"), ("Maximum of CPU/GPU", "max_cpu_gpu"))
        if not is_rtl() else
        (("پردازنده", "cpu"), ("گرافیک", "gpu"), ("بیشینه پردازنده/گرافیک", "max_cpu_gpu"))
    ][0]
    Segmented(fan_body, [(rtl(label), value) for label, value in source_options],
              fan_source_var).pack(fill="x")
    L(fan_body, "Controllable fans" if not is_rtl() else "فن‌های قابل کنترل",
      10, True, bg="card").pack(anchor=anchor_start(), pady=(sc(14), sc(5)))
    fan_target_box.pack_configure(padx=sc(2))
    L(fan_body, "Fan curve points" if not is_rtl() else "نقاط منحنی فن",
      10, True, bg="card").pack(anchor=anchor_start(), pady=(sc(12), sc(5)))
    point_header = tk.Frame(fan_body, bg=C["card"])
    point_header.pack(fill="x")
    L(point_header, "Temperature °C", 8, fg="muted", bg="card").pack(side=side_start(), expand=True, fill="x")
    L(point_header, "Fan speed % (min 30%)", 8, fg="muted", bg="card").pack(side=side_start(), expand=True, fill="x")
    for index, (temp_var, speed_var) in enumerate(fan_point_vars, 1):
        row = tk.Frame(fan_body, bg=C["card"])
        row.pack(fill="x", pady=sc(3))
        L(row, f"{index}.", 9, True, fg="muted", bg="card", width=3).pack(side=side_start())
        temp_entry = tk.Entry(row, textvariable=temp_var, width=8, justify="center",
                              bg=C["input"], fg=C["text"], insertbackground=C["text"],
                              relief="flat", highlightthickness=1,
                              highlightbackground=C["border"], highlightcolor=C["accent"],
                              font=F(10))
        temp_entry.pack(side=side_start(), fill="x", expand=True, padx=(0, sc(8)), ipady=sc(5))
        speed_entry = tk.Entry(row, textvariable=speed_var, width=8, justify="center",
                               bg=C["input"], fg=C["text"], insertbackground=C["text"],
                               relief="flat", highlightthickness=1,
                               highlightbackground=C["border"], highlightcolor=C["accent"],
                               font=F(10))
        speed_entry.pack(side=side_start(), fill="x", expand=True, ipady=sc(5))
    L(fan_body,
      "The curve must rise with temperature. Outputs are clamped to at least 30% to reduce fan-stall risk. Turning this off restores BIOS/firmware fan control."
      if not is_rtl() else
      "منحنی باید با افزایش دما صعودی باشد. حداقل سرعت ۳۰٪ است؛ با خاموش‌کردن، کنترل BIOS بازمی‌گردد.",
      8, fg="muted", bg="card", px=760, ch=60).pack(fill="x", pady=(sc(10), 0))

    def refresh_fan_targets(data=None):
        controls = (data or {}).get("fan_controls", []) if data else []
        existing = set(fan_target_vars)
        available = {item["id"]: item for item in controls}
        if set(available) != existing:
            for child in fan_target_box.winfo_children():
                child.destroy()
            fan_target_vars.clear()
            for control_id, item in available.items():
                var = tk.BooleanVar(value=control_id in fan_curve_cfg["targets"])
                fan_target_vars[control_id] = var
                row = tk.Frame(fan_target_box, bg=C["card"])
                row.pack(fill="x", pady=sc(2))
                Toggle(row, var).pack(side=side_start(), padx=(0, sc(8)))
                L(row, f'{item["name"]}  ·  {item["hardware"]}  ({item["minimum"]:.0f}–{item["maximum"]:.0f}%)',
                  9, bg="card").pack(side=side_start(), fill="x", expand=True)
            if not available:
                L(fan_target_box,
                  "No writable motherboard fan controls detected. Your BIOS may not expose software control for this hardware."
                  if not is_rtl() else
                  "خروجی قابل کنترل شناسایی نشد؛ ممکن است BIOS کنترل نرم‌افزاری را ارائه نکند.",
                  9, fg="muted", bg="bg", px=700, ch=60).pack(fill="x")
        status = (data or {}).get("fan_curve_status", {})
        if status.get("active"):
            text = f'Active · {status.get("applied", 0)} fan(s) · {status.get("temperature", 0):.1f}°C'
            color = C["good"]
        elif fan_enabled_var.get():
            text, color = "Enabled · waiting for a compatible fan or temperature input", C["warn"]
        else:
            text, color = "Off · BIOS/firmware controls fan speed", C["muted"]
        fan_status_label.config(text=rtl(text), fg=color)

    def save_fan_curve():
        try:
            points = []
            for temp_var, speed_var in fan_point_vars:
                temp, speed = int(temp_var.get()), int(speed_var.get())
                if not 25 <= temp <= 95 or not 30 <= speed <= 100:
                    raise ValueError
                points.append([temp, speed])
            if any(points[i][0] >= points[i+1][0] for i in range(3)):
                raise ValueError
            if any(points[i][1] > points[i+1][1] for i in range(3)):
                raise ValueError
            selected = [key for key, var in fan_target_vars.items() if var.get()]
            if fan_enabled_var.get() and not selected:
                messagebox.showwarning("TempMonitor",
                    "Select at least one supported CPU/case fan control before enabling the curve.",
                    parent=win)
                return
            previous = dict(fan_curve_cfg)
            previous["targets"] = list(fan_curve_cfg["targets"])
            fan_curve_cfg.update(
                enabled=bool(fan_enabled_var.get()),
                source=fan_source_var.get(),
                targets=selected,
                points=points,
            )
            if not save_config():
                fan_curve_cfg.update(previous)
                raise OSError("Could not save fan curve settings.")
            fan_status_label.config(
                text="Saved · fan curve will apply on the next sensor update" if fan_enabled_var.get()
                else "Off · BIOS/firmware fan control restored on next sensor update",
                fg=C["good"] if fan_enabled_var.get() else C["muted"])
        except (ValueError, TypeError, OSError):
            messagebox.showerror("TempMonitor",
                "Check the four points: temperatures must increase, speeds must not decrease, and values must be within the displayed ranges.",
                parent=win)

    Btn(fan_body, "Apply fan curve" if not is_rtl() else "اعمال منحنی فن",
        save_fan_curve).pack(side=side_end(), pady=(sc(14), 0))
    L(fc_content,
      "Safety: GPU fan control is excluded in hardware discovery and in the write path. GPU temperature is input-only."
      if not is_rtl() else
      "ایمنی: کنترل فن GPU در شناسایی و مسیر نوشتن حذف شده است؛ دمای GPU فقط ورودی است.",
      8, fg="muted", bg="bg", px=760, ch=50).pack(fill="x", pady=(sc(4), sc(12)))

    def show_tab(*_):
        frames = {
            "overview": ov,
            "system": sy,
            "sensors": se,
            "process": pr,
            "health": he,
            "fan_curve": fc,
        }
        page_titles = {
            "overview": tt("tab_overview"),
            "system": tt("tab_system"),
            "sensors": tt("tab_sensors"),
            "process": "پردازش‌ها" if is_rtl() else "Processes",
            "health": "مرکز سلامت" if is_rtl() else "Health Center",
            "fan_curve": "کنترل فن" if is_rtl() else "Fan Curve",
        }
        settext(header_page, page_titles.get(v_tab.get(), page_titles["overview"]))
        nav.draw()
        if drawer_state["open"]:
            request_close_drawer()
        frames.get(v_tab.get(), ov).tkraise()
        if v_tab.get() == "process":
            process_update()
        elif v_tab.get() == "overview" and fan_animation["canvas"] is not None:
            update_chart(last["pts"])

    v_tab.trace_add("write", show_tab)
    show_tab()
    for i, (_, key) in enumerate(nav.btns, 1):
        win.bind(f"<Control-Key-{i}>", lambda e, value=key: v_tab.set(value))

    # --- Overview: local system identity and trustworthy live context ---
    overview_intro, intro_copy = card(ov_content, pad=14)
    overview_intro.pack(fill="x", pady=(sc(4), sc(5)))
    try:
        machine = socket.gethostname() or "PC"
    except OSError:
        machine = "PC"
    intro_top = tk.Frame(intro_copy, bg=C["card"])
    intro_top.pack(fill="x")
    identity = L(intro_top, machine, 19, True, bg="card")
    identity.pack(fill="x")
    intro_top.bind("<Configure>", lambda e: identity.configure(
        wraplength=max(1, e.width-sc(4))))
    intro_meta = L(intro_copy, tt("no_data_yet"), 9, fg="muted", bg="card")
    intro_meta.pack(fill="x", pady=(sc(3), 0))
    intro_copy.bind("<Configure>", lambda e: intro_meta.configure(
        wraplength=max(1, e.width-sc(4))))
    ban = tk.Frame(intro_copy, bg=C["card2"])
    ban.pack(fill="x", pady=(sc(10), 0))
    ban_lbl = tk.Label(
        ban, text=rtl(tt("no_data_yet")), font=F(9, True), padx=sc(10), pady=sc(7),
        anchor=anchor_start(), justify="right" if is_rtl() else "left",
        bg=C["card2"], fg=C["muted"],
    )
    ban_lbl.pack(fill="x")
    ban.bind("<Configure>", lambda e: ban_lbl.configure(wraplength=max(1, e.width-sc(24))))

    overview_grid = tk.Frame(ov_content, bg=C["bg"])
    overview_grid.pack(fill="x", pady=(sc(8), 0))
    for column in range(3):
        overview_grid.columnconfigure(column, weight=1, uniform="overview")

    def make_ring(parent):
        caption = rtl("بار") if is_rtl() else "Load"
        return meter(parent, C, F, sc, caption, lambda: v_tab.get()=="overview" and win.winfo_viewable(), size_px=116)

    def overview_card(parent, column, title, color="accent"):
        outer, inner = card(parent, pad=16)
        outer.grid(
            row=0, column=column, sticky="nsew",
            padx=(0, sc(5)) if column == 0 else (sc(5), 0),
        )
        head = tk.Frame(inner, bg=C["card"])
        head.pack(fill="x", pady=(0, sc(7)))
        tone = C["link"] if color=="accent" else C[color]
        tk.Frame(head, bg=tone, width=sc(3), height=sc(19)).pack(side=side_start())
        L(head, title, 12, True, bg="card").pack(side=side_start(), padx=sc(8))
        return inner

    def make_device_panel(column, tag, color_key):
        inner = overview_card(overview_grid, column, tag, color_key)
        name = tk.Label(
            inner, text="—", font=F(9), fg=C["muted"], bg=C["card"],
            anchor=anchor_start(), justify="right" if is_rtl() else "left",
        )
        name.pack(fill="x", pady=(0, sc(6)))
        inner.bind("<Configure>", lambda e: name.config(wraplength=max(1,e.width-sc(4))))
        device_body = tk.Frame(inner, bg=C["card"])
        device_body.pack(fill="x")
        gauge, set_gauge = make_ring(device_body)
        gauge.pack(side=side_start(), padx=(sc(10), 0) if is_rtl() else (0, sc(10)))
        details = tk.Frame(device_body, bg=C["card"])
        details.pack(side=side_start(), fill="both", expand=True)
        L(details, tt("temp"), 9, fg="muted", bg="card").pack(fill="x", pady=(sc(10), 0))
        temp = tk.Label(
            details, text="—", font=F(25, True), fg=C["text"], bg=C["card"],
            anchor=anchor_start(),
        )
        temp.pack(fill="x", pady=(sc(1), sc(3)))
        load = tk.Label(
            details, text="—", font=F(9, True), fg=C[color_key], bg=C["card"],
            anchor=anchor_start(), justify="right" if is_rtl() else "left",
        )
        load.pack(fill="x")
        details.bind("<Configure>", lambda e: (
            temp.configure(wraplength=max(1,e.width-sc(2))),
            load.configure(wraplength=max(1,e.width-sc(2))),
        ))
        tk.Frame(inner, bg=C["border"], height=1).pack(fill="x", pady=(sc(10), sc(3)))
        kv = KV(inner, C["card"])
        kv.pack(fill="x", pady=(sc(7), 0))
        return {
            "name": name, "temp": temp, "load": load, "kv": kv,
            "gauge": set_gauge, "color": C[color_key], "outer": inner.master,
        }

    cpu_c = make_device_panel(0, "CPU", "cpu")
    gpu_c = make_device_panel(1, "GPU", "gpu")
    dashboard_cards = {
        "cpu": cpu_c["outer"],
        "gpu": gpu_c["outer"],
    }

    ram_inner = overview_card(overview_grid, 2, tt("ram_title"), "ram")
    ram_identity = L(ram_inner, tt("ram_title"), 9, fg="muted", bg="card")
    ram_identity.pack(fill="x", pady=(0, sc(6)))
    ram_body = tk.Frame(ram_inner, bg=C["card"])
    ram_body.pack(fill="x")
    ram_overview_gauge, set_ram_overview_gauge = make_ring(ram_body)
    ram_overview_gauge.pack(side=side_start(), padx=(sc(9), 0) if is_rtl() else (0, sc(9)))
    ram_overview_details = tk.Frame(ram_body, bg=C["card"])
    ram_overview_details.pack(side=side_start(), fill="both", expand=True)
    ram_overview_value = tk.Label(
        ram_overview_details, text="—", font=F(22, True),
        fg=C["text"], bg=C["card"], anchor=anchor_start(),
    )
    ram_overview_value.pack(fill="x", pady=(sc(10), sc(2)))
    ram_overview_caption = L(
        ram_overview_details, tt("ram_used"), 8, fg="muted", bg="card"
    )
    ram_overview_caption.pack(fill="x")
    def fit_ram(event):
        width = max(1, event.width-sc(4))
        ram_overview_caption.configure(wraplength=width)
        ram_overview_value.configure(wraplength=width)
    ram_overview_details.bind("<Configure>", fit_ram)
    tk.Frame(ram_inner, bg=C["border"], height=1).pack(fill="x", pady=(sc(10), sc(3)))
    ram_overview_kv = KV(ram_inner, C["card"])
    ram_overview_kv.pack(fill="x", pady=(sc(7), 0))
    dashboard_cards["ram"] = ram_inner.master

    # Secondary row: storage, cooling and network at-a-glance.
    secondary_heading = tk.Frame(ov_content, bg=C["bg"])
    secondary_heading.pack(fill="x", pady=(sc(17), sc(2)))
    L(
        secondary_heading,
        "موارد و خنک‌سازی" if is_rtl() else "Resources & cooling",
        10, True, bg="bg",
    ).pack(side=side_start())
    overview_secondary = tk.Frame(ov_content, bg=C["bg"])
    overview_secondary.pack(fill="x", pady=(sc(6), 0))
    for column in range(3):
        overview_secondary.columnconfigure(column, weight=1, uniform="overview-secondary")

    drive_inner = overview_card(overview_secondary, 0, tt("storage_title"), "accent")
    drive_summary = L(drive_inner, "—", 13, True, bg="card")
    drive_summary.pack(fill="x", pady=(0, sc(5)))
    drive_inner.bind("<Configure>", lambda e: drive_summary.config(wraplength=max(1,e.width-sc(4))))
    overview_drive_list = BarList(drive_inner, C["card"])
    overview_drive_list.pack(fill="x")
    dashboard_cards["storage"] = drive_inner.master

    fan_inner = overview_card(overview_secondary, 1, tt("fan"), "good")
    fan_summary = L(fan_inner, "—", 13, True, bg="card")
    fan_summary.pack(fill="x", pady=(0, sc(5)))
    fan_inner.bind("<Configure>", lambda e: fan_summary.config(wraplength=max(1,e.width-sc(4))))
    fan_body = tk.Frame(fan_inner, bg=C["card"])
    fan_body.pack(fill="x")
    fan_canvas_size = sc(65)
    overview_fan_canvas = tk.Canvas(
        fan_body, width=fan_canvas_size, height=fan_canvas_size,
        bg=C["card"], highlightthickness=0, bd=0,
    )
    overview_fan_canvas.pack(side=side_start(), padx=(0, sc(8)))
    overview_fan_kv = KV(fan_body, C["card"])
    overview_fan_kv.pack(side=side_start(), fill="both", expand=True)
    fan_animation["canvas"] = overview_fan_canvas
    dashboard_cards["cooling"] = fan_inner.master

    def draw_fan(angle=0.0, active=False):
        canvas = overview_fan_canvas
        canvas.delete("fan")
        size = fan_canvas_size
        center = size / 2
        scale = SCALE
        # Soft teal colors with simulated transparency
        blade_color = (
            blend(C["gpu"], C["card"], 0.5)
            if active else blend(C["muted"], C["card"], 0.5)
        )

        outline = (
            blend(C["gpu"], C["card"], 0.35)
            if active else blend(C["muted"], C["card"], 0.35)
        )
        radius = size * 0.39
        # Three rounded-looking tapered blades, rotated around the hub.
        for blade in range(3):
            base = math.radians(angle + blade * 120)
            local = [
                (7 * scale, -3 * scale),
                (radius * 0.78, -radius * 0.52),
                (radius, -radius * 0.18),
                (radius * 0.72, radius * 0.20),
                (7 * scale, 3 * scale),
            ]
            points = []
            for x, y in local:
                points.extend((
                    center + x * math.cos(base) - y * math.sin(base),
                    center + x * math.sin(base) + y * math.cos(base),
                ))
            canvas.create_polygon(
                *points, fill=blade_color, outline=outline,
                width=max(1, sc(1)), smooth=True, tags="fan",
            )
        canvas.create_oval(
            center - sc(5), center - sc(5),
            center + sc(5), center + sc(5),
            fill=blend(C["gpu"], C["card"], 0.16) if active else C["card2"],
            outline=outline, width=max(1, sc(1)), tags="fan",
        )
        canvas.create_oval(
            center - sc(1), center - sc(1),
            center + sc(1), center + sc(1),
            fill=blend(C["gpu"], C["card"], 0.55) if active else C["muted"],
            outline="", tags="fan",
        )

    def stop_fan_animation():
        was_active = fan_animation["active"] or fan_animation["after_id"] is not None
        if fan_animation["after_id"] is not None:
            try:
                win.after_cancel(fan_animation["after_id"])
            except tk.TclError:
                pass
            fan_animation["after_id"] = None
        fan_animation["active"] = False
        if was_active:
            draw_fan(fan_animation["angle"], active=False)

    def animate_fan():
        fan_animation["after_id"] = None
        if not _alive(win):
            return
        if (v_tab.get() != "overview" or not win.winfo_viewable()
                or not dashboard_cards["cooling"].winfo_ismapped()):
            stop_fan_animation()
            return
        rpm = fan_animation["rpm"]
        if rpm is None or rpm <= 0:
            stop_fan_animation()
            return
        # Map real RPM to a restrained visual speed (maximum 2 rotations/sec).
        rotations_per_second = min(float(rpm) / 1200.0, 2.0)
        fan_animation["angle"] = (
            fan_animation["angle"] + 360.0 * rotations_per_second * 0.05
        ) % 360.0
        draw_fan(fan_animation["angle"], active=True)
        try:
            fan_animation["after_id"] = win.after(50, animate_fan)
        except tk.TclError:
            fan_animation["after_id"] = None

    def set_fan_animation(rpm):
        if rpm is None or rpm <= 0:
            fan_animation["rpm"] = None if rpm is None else 0.0
            stop_fan_animation()
            return
        fan_animation["rpm"] = float(rpm)
        if (fan_animation["after_id"] is None and v_tab.get()=="overview"
                and dashboard_cards["cooling"].winfo_ismapped()):
            fan_animation["active"] = True
            draw_fan(fan_animation["angle"], active=True)
            fan_animation["after_id"] = win.after(50, animate_fan)

    draw_fan()

    network_inner = overview_card(overview_secondary, 2, tt("net_title"), "accent")
    overview_net_name = L(network_inner, "—", 9, fg="muted", bg="card")
    overview_net_name.pack(fill="x", pady=(0, sc(4)))
    network_inner.bind("<Configure>", lambda e: overview_net_name.configure(
        wraplength=max(1,e.width-sc(4))))
    rate_row = tk.Frame(network_inner, bg=C["card"])
    rate_row.pack(fill="x")
    rate_labels = {}
    for i, (direction, title, symbol) in enumerate((
        ("down", tt("net_down"), "↓"), ("up", tt("net_up"), "↑")
    )):
        column = 1-i if is_rtl() else i
        rate_row.columnconfigure(column, weight=1, uniform="rates")
        box = tk.Frame(rate_row, bg=C["card"])
        box.grid(row=0, column=column, sticky="nsew", padx=sc(2))
        L(box, f"{symbol} {title}", 9, True, fg=C["network_"+direction], bg="card").pack(fill="x")
        value = L(box, "—", 13, True, bg="card")
        value.pack(fill="x", pady=(sc(2), 0))
        box.bind("<Configure>", lambda e, v=value: v.configure(wraplength=max(1, e.width-sc(3))))
        rate_labels[direction] = value
    network_trend = NetworkTrend()
    network_chart = NetworkChart(network_inner, C, F, sc, fmt_rate,
                                 rtl(tt("no_data_yet")))
    network_chart.pack(fill="x", pady=(sc(4), 0))
    dashboard_cards["network"] = network_inner.master
    L(network_inner, "نمونه‌های اخیر" if is_rtl() else "Recent samples · current adapter",
      8, fg="muted", bg="card").pack(fill="x")

    trend_heading = tk.Frame(ov_content, bg=C["bg"])
    trend_heading.pack(fill="x", pady=(sc(17), sc(2)))
    L(
        trend_heading,
        "روند عملکرد" if is_rtl() else "Performance trends",
        10, True, bg="bg",
    ).pack(side=side_start())
    co, ci = card(ov_content, pad=14)
    co.pack(fill="both", expand=True, pady=(sc(6), 0))
    dashboard_cards["trends"] = co
    ch = tk.Frame(ci, bg=C["card"])
    ch.pack(fill="x")
    L(ch, "Performance history" if not is_rtl() else "تاریخچه عملکرد",
      10, True, bg="card").pack(side=side_start())
    chart_span = tk.StringVar(value="10m")
    range_row = tk.Frame(ci, bg=C["card"])
    range_row.pack(fill="x", pady=(sc(6), 0))
    chart_range = Segmented(
        range_row,
        (("5m", "5m"), ("10m", "10m"), ("1h", "1h"),
         ("24h", "24h"), ("7d", "7d")),
        chart_span,
    )
    chart_range.pack(side=side_start())
    for key, txt in (("gpu", "GPU"), ("cpu", "CPU")):
        tk.Label(
            ch, text="●  " + txt, font=F(8, True),
            fg=C[key], bg=C["card"],
        ).pack(side=side_end(), padx=sc(5))
    canvas = tk.Canvas(
        ci, width=sc(640), height=sc(210),
        bg=C["card"], highlightthickness=0,
    )
    canvas.pack(fill="both", expand=True, pady=(sc(8), 0))
    last = {"pts": []}
    canvas.bind(
        "<Configure>",
        lambda e: draw_chart(
            canvas, last["pts"], 300 if chart_span.get() == "5m" else 600
        ),
    )
    history_cache = {"loaded_at": 0.0, "rows": [], "range_cache": {}}
    chart_cache = {"signature": None}
    chart_stats = tk.Label(
        ci, text="", font=F(8), fg=C["muted"], bg=C["card"],
        anchor=anchor_start(), justify="right" if is_rtl() else "left",
    )
    chart_stats.pack(fill="x", pady=(sc(5), 0))
    report_row = tk.Frame(ci, bg=C["card"])
    report_row.pack(fill="x", pady=(sc(5), 0))
    report_button = Btn(
        report_row,
        "Export analytics report" if not is_rtl() else "خروجی گزارش تحلیلی",
        lambda: export_analytics_report(),
        kind="ghost",
    )
    report_button.pack(side=side_end())

    def selected_chart_data(live_points):
        selected = chart_span.get()
        seconds = {"5m": 300, "10m": 600, "1h": 3600,
                   "24h": 86400, "7d": 7 * 86400}[selected]
        if seconds <= 600:
            rows = [
                (point[0], point[1], point[2])
                for point in live_points
                if point[0] >= time.time() - seconds
            ]
        else:
            now = time.time()
            if now - history_cache["loaded_at"] >= 30:
                history_cache["rows"] = read_history()
                history_cache["loaded_at"] = now
                history_cache["range_cache"].clear()
            if selected not in history_cache["range_cache"]:
                history_cache["range_cache"][selected] = [
                    (row[0], row[1], row[3])
                    for row in history_cache["rows"]
                    if row[0] >= now - seconds
                ]
            rows = history_cache["range_cache"][selected]
        return seconds, rows

    def update_chart(points):
        seconds, selected_rows = selected_chart_data(points)
        latest_ts = selected_rows[-1][0] if selected_rows else None
        signature = (
            chart_span.get(), len(selected_rows), latest_ts,
            history_cache["loaded_at"] if seconds > 600 else latest_ts,
        )
        if signature == chart_cache["signature"]:
            return
        chart_cache["signature"] = signature
        draw_chart(canvas, downsample_history(selected_rows, 1000), seconds)
        stats = summarize_history(selected_rows)
        def fmt_stat(key, title):
            item = stats.get(key)
            if not item:
                return f"{title}: --"
            return (
                f"{title} avg {conv(item['average']):.1f}°  "
                f"peak {conv(item['maximum']):.1f}°"
            )
        latest_data, _ = snapshot()
        poll_ms = (latest_data or {}).get("collection_ms")
        diagnostic = (
            f"Poll {poll_ms:.1f} ms" if isinstance(poll_ms, (int, float))
            else "Poll --"
        )
        chart_stats.config(
            text="   ·   ".join((
                fmt_stat("cpu", "CPU"),
                fmt_stat("gpu", "GPU"),
                f"{stats['samples']} samples",
                diagnostic,
            ))
        )

    def export_analytics_report():
        seconds, selected_rows = selected_chart_data(last["pts"])
        if not selected_rows:
            messagebox.showinfo(
                "TempMonitor",
                "There is no history available for this time range."
                if not is_rtl() else "برای این بازه زمانی داده‌ای موجود نیست.",
                parent=win,
            )
            return
        path = filedialog.asksaveasfilename(
            parent=win,
            title="Export analytics report",
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="TempMonitor_Analytics.csv",
        )
        if not path:
            return
        summary = summarize_history(selected_rows)
        with open(path, "w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.writer(handle)
            writer.writerow(["TempMonitor analytics report"])
            writer.writerow(["Range seconds", seconds])
            writer.writerow(["Samples", summary["samples"]])
            for key in ("cpu", "gpu"):
                item = summary.get(key)
                writer.writerow([key.upper(), "Average", "Peak", "Minimum", "Latest"])
                if item:
                    writer.writerow([
                        "", f"{item['average']:.2f}", f"{item['maximum']:.2f}",
                        f"{item['minimum']:.2f}", f"{item['latest']:.2f}",
                    ])
                else:
                    writer.writerow(["", "", "", "", ""])
            writer.writerow([])
            writer.writerow(["Timestamp", "CPU temperature", "GPU temperature"])
            full_history = read_history()
            health = compute_health(full_history)
            current_data, _ = snapshot()
            writer.writerow([])
            writer.writerow(["Cooling health score"])
            for device in ("cpu", "gpu"):
                result = health.get(device, {})
                writer.writerow([
                    device.upper(),
                    result.get("score", ""),
                    result.get("status", "unknown"),
                ])
            writer.writerow([
                "Latest collection time (ms)",
                (current_data or {}).get("collection_ms", ""),
            ])
            writer.writerow([
                "GPU thermal throttle status",
                (current_data or {}).get("gpu_thr_status", "unknown"),
            ])
            writer.writerow([
                "Detected hardware devices",
                len((current_data or {}).get("hardware_devices", [])),
            ])
            writer.writerow([])
            writer.writerow(["Timestamp", "CPU temperature", "GPU temperature"])
            for ts, cpu_value, gpu_value in selected_rows:
                writer.writerow([
                    time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts)),
                    cpu_value, gpu_value,
                ])
        messagebox.showinfo(
            "TempMonitor",
            "Analytics report exported successfully."
            if not is_rtl() else "گزارش با موفقیت ذخیره شد.",
            parent=win,
        )

    chart_span.trace_add("write", lambda *_: update_chart(last["pts"]))
    canvas.bind("<Configure>", lambda e: update_chart(last["pts"]))

    ho, hi_ = card(ov_content, pad=12)
    ho.pack(fill="x", pady=(sc(10), 0))
    L(hi_, tt("health_title"), 10, True, bg="card").pack(fill="x")
    hbody = tk.Frame(hi_, bg=C["card"])
    hbody.pack(fill="x", pady=(sc(4), 0))

    page_heading(
        he_content,
        "Health Center" if not is_rtl() else "مرکز سلامت",
        "Cooling health trends and available hardware diagnostics" if not is_rtl()
        else "وضعیت خنک‌سازی و عیب‌یابی سخت‌افزار",
        C, F, sc, is_rtl(),
    )
    health_outer, health_body = card(he_content, pad=16)
    health_outer.pack(fill="x", pady=(0, sc(12)))
    health_note_outer, health_note_body = card(he_content, pad=14)
    health_note_outer.pack(fill="x")
    L(
        health_note_body,
        "Health scores are based on recorded temperature history. Enable history recording and allow enough time for a useful baseline. These scores are guidance, not a hardware failure prediction."
        if not is_rtl() else
        "امتیاز سلامت بر اساس تاریخچه دما محاسبه می‌شود و پیش‌بینی خرابی سخت‌افزار نیست.",
        9, fg="muted", bg="card", px=650, ch=80,
    ).pack(fill="x")

    sy_content.columnconfigure((0, 1), weight=1, uniform="s")

    def sys_card(title, c_, r_, span=1):
        if span == 1 and is_rtl():
            c_ = 1 - c_
        co_, ci_ = card(sy_content, pad=12)
        px = (0, 0) if span == 2 else ((0, sc(6)) if c_ == 0 else (sc(6), 0))
        co_.grid(row=r_, column=0 if span == 2 else c_, columnspan=span,
                 sticky="nsew", padx=px, pady=(sc(12) if r_ == 0 else sc(10), 0))
        head = tk.Frame(ci_, bg=C["card"])
        head.pack(fill="x")
        L(head, title, 10, True, bg="card").pack(side=side_start())
        return ci_, head

    ram_ci, _ = sys_card(tt("ram_title"), 0, 0)
    ram_big = tk.Label(ram_ci, text="--", font=F(26, True), bg=C["card"], fg=C["text"],
                       anchor=anchor_start())
    ram_big.pack(fill="x", pady=(sc(4), sc(2)))
    ram_bar = Bar(ram_ci, 8)
    ram_bar.pack(fill="x", pady=(0, sc(8)))
    ram_kv = KV(ram_ci, C["card"])
    ram_kv.pack(fill="x")

    drv_ci, _ = sys_card(tt("storage_title"), 1, 0)
    drv_list = BarList(drv_ci, C["card"])
    drv_list.pack(fill="x", pady=(sc(4), 0))

    net_ci, net_head = sys_card(tt("net_title"), 0, 1)
    net_name = tk.Label(net_ci, text="", font=F(8), fg=C["muted"], bg=C["card"])
    net_name.pack(anchor=anchor_start())
    net_kv = KV(net_ci, C["card"])
    net_kv.pack(fill="x", pady=(sc(6), 0))

    dsk_ci, _ = sys_card(tt("disks_title"), 1, 1)
    dsk_kv = KV(dsk_ci, C["card"])
    dsk_kv.pack(fill="x", pady=(sc(6), 0))

    sys_ci, _ = sys_card(tt("sys_title"), 0, 2, span=2)
    sys_kv = KV(sys_ci, C["card"])
    sys_kv.pack(fill="x", pady=(sc(6), 0))

    panel_keys = {outer: key for key, outer in dashboard_cards.items()}

    def panel_visible(outer):
        return cfg["dashboard"]["panels"].get(panel_keys[outer], True)

    def min_card_width():
        return sc(card_metrics(cfg["dashboard"]["card_size"])[1])

    grid_refreshes = [
        responsive_cards(group, group.winfo_children(), 3, sc, is_rtl(),
                         visible=panel_visible, minimum=min_card_width)
        for group in (overview_grid, overview_secondary)
    ]

    empty_dashboard = L(ov_content,
        "No dashboard cards selected. Open the menu and choose Customize."
        if not is_rtl() else "کارتی انتخاب نشده است؛ از منو شخصی‌سازی را انتخاب کنید.",
        10, fg="muted", bg="bg", px=620)

    def apply_dashboard_layout():
        prefs = cfg["dashboard"]
        visible = prefs["panels"]
        compact = prefs["mode"] == "compact"
        pad, _ = card_metrics(prefs["card_size"])
        for outer in dashboard_cards.values():
            # card() has one packed sheen and one packed content frame.
            inner = outer.winfo_children()[-1]
            inner.pack_configure(padx=sc(pad), pady=sc(pad))
        for refresh_grid in grid_refreshes:
            refresh_grid()
        # This parent uses pack only. Repack in a stable, predictable order.
        for section in (overview_intro, overview_grid, secondary_heading,
                        overview_secondary, trend_heading, dashboard_cards["trends"],
                        ho, empty_dashboard):
            section.pack_forget()
        spacing = sc(5 if compact else 10)
        if not compact:
            overview_intro.pack(fill="x", pady=(sc(4), sc(5)))
        if any(visible[k] for k in ("cpu", "gpu", "ram")):
            overview_grid.pack(fill="x", pady=(spacing, 0))
        if any(visible[k] for k in ("storage", "cooling", "network")):
            if not compact:
                secondary_heading.pack(fill="x", pady=(sc(17), sc(2)))
            overview_secondary.pack(fill="x", pady=(spacing, 0))
        if visible["trends"]:
            if not compact:
                trend_heading.pack(fill="x", pady=(sc(17), sc(2)))
            dashboard_cards["trends"].pack(fill="both", expand=True, pady=(spacing, 0))
        if not any(visible.values()):
            empty_dashboard.pack(fill="x", pady=sc(20))
        # Historical health summary is independent of the customizable cards.
        ho.pack(fill="x", pady=(spacing, 0))
        if not visible["cooling"]:
            stop_fan_animation()

    customizer = {"window": None}

    def open_dashboard_customizer():
        if _alive(customizer["window"]):
            customizer["window"].lift()
            return
        prefs = cfg["dashboard"]
        panel_vars = {
            key: tk.BooleanVar(value=prefs["panels"][key])
            for key in dashboard_cards
        }
        size_var = tk.StringVar(value=prefs["card_size"])
        mode_var = tk.StringVar(value=prefs["mode"])
        accent_var = tk.StringVar(value=prefs["accent"])
        dlg = tk.Toplevel(win)
        customizer["window"] = dlg
        dlg.title("Dashboard personalization" if not is_rtl() else "شخصی‌سازی داشبورد")
        dlg.configure(bg=C["bg"])
        dlg.transient(win)
        style_titlebar(dlg)
        content = viewport(dlg, C["bg"], sc, 490, 530)
        actions = tk.Frame(dlg, bg=C["bg"])
        actions.pack(side="bottom", before=content.master.master, fill="x", padx=sc(18), pady=sc(12))
        panel_title = L(content, "Visible panels" if not is_rtl() else "پنل‌های قابل نمایش", 12, True, bg="bg")
        panel_title.pack(anchor=anchor_start(), padx=sc(18), pady=(sc(16), sc(6)))
        panel_labels = {
            "cpu":"CPU", "gpu":"GPU", "ram":tt("ram_title"), "storage":tt("storage_title"),
            "cooling":tt("fan"), "network":tt("net_title"),
            "trends":"Performance trends" if not is_rtl() else "روند عملکرد",
        }
        for key, var in panel_vars.items():
            row = tk.Frame(content, bg=C["bg"])
            row.pack(fill="x", padx=sc(18), pady=sc(2))
            L(row, panel_labels[key], 9, bg="bg").pack(side=side_start())
            Toggle(row, var).pack(side=side_end())
        L(content, "Card size" if not is_rtl() else "اندازه کارت", 10, True, bg="bg").pack(anchor=anchor_start(), padx=sc(18), pady=(sc(10), sc(3)))
        sizes = [("Compact","compact"),("Standard","standard"),("Large","large")] if not is_rtl() else [("فشرده","compact"),("معمولی","standard"),("بزرگ","large")]
        Segmented(content, [(rtl(text), value) for text, value in sizes], size_var).pack(fill="x", padx=sc(18))
        L(content, "Dashboard mode" if not is_rtl() else "حالت داشبورد", 10, True, bg="bg").pack(anchor=anchor_start(), padx=sc(18), pady=(sc(10), sc(3)))
        modes = [("Compact","compact"),("Expanded","expanded")] if not is_rtl() else [("فشرده","compact"),("گسترده","expanded")]
        Segmented(content, [(rtl(text), value) for text, value in modes], mode_var).pack(fill="x", padx=sc(18))
        L(content, "Accent color" if not is_rtl() else "رنگ اصلی", 10, True, bg="bg").pack(anchor=anchor_start(), padx=sc(18), pady=(sc(10), sc(3)))
        accents = [("Cyan","cyan"),("Violet","violet"),("Emerald","emerald"),("Blue","blue"),("Amber","amber")] if not is_rtl() else [("فیروزه‌ای","cyan"),("بنفش","violet"),("سبز","emerald"),("آبی","blue"),("کهربایی","amber")]
        Segmented(content, [(rtl(text), value) for text, value in accents], accent_var).pack(fill="x", padx=sc(18), pady=(0, sc(16)))

        def apply_dashboard_preferences():
            previous = {**prefs, "panels": dict(prefs["panels"])}
            prefs.update(
                panels={key: bool(var.get()) for key, var in panel_vars.items()},
                card_size=size_var.get(), mode=mode_var.get(), accent=accent_var.get(),
            )
            if save_config() is False:
                prefs.update(previous)
                messagebox.showerror("TempMonitor",
                    "Could not save dashboard preferences. Please try again."
                    if not is_rtl() else "ذخیره تنظیمات ممکن نبود.", parent=dlg)
                return
            dlg.destroy()
            if previous["accent"] != prefs["accent"]:
                refresh_live_accent()
            apply_dashboard_layout()
            # Remain on the same window and retain history and all active workers.

        Btn(actions, "Apply" if not is_rtl() else "اعمال", apply_dashboard_preferences).pack(side=side_end())
        Btn(actions, tt("btn_cancel"), dlg.destroy, kind="ghost").pack(side=side_end(), padx=sc(7))
        dlg.bind("<Escape>", lambda _e: dlg.destroy())
        dlg.update_idletasks()
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        width = min(max(sc(490), dlg.winfo_reqwidth()), sw-30)
        height = min(dlg.winfo_reqheight(), sh-80)
        dlg.geometry(f"{width}x{height}+{max(0,min(win.winfo_rootx()+sc(50),sw-width))}+{max(0,min(win.winfo_rooty()+sc(50),sh-height))}")
        dlg.grab_set()

    apply_dashboard_layout()
    responsive_cards(sy_content, sy_content.winfo_children(), 2, sc, is_rtl())
    g = parse_geo(cfg.get("monitor_geometry"))
    if g:
        w, h, x, y = g
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        w, h = max(sc(480), min(w, sw)), max(sc(430), min(h, sh-80))
        x, y = max(0, min(x, sw - w)), max(0, min(y, sh - h - sc(40)))
        win.geometry(f"{w}x{h}+{x}+{y}")
    else:
        sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
        w, h = min(sc(1130), sw-36), min(sc(890), sh-85)
        win.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//3}")

    def on_cfg(e):
        if e.widget is not win:
            return
        if geo_job["id"]:
            win.after_cancel(geo_job["id"])
        geo_job["id"] = win.after(500, save_geo)

    win.bind("<Configure>", on_cfg, add="+")
    win.protocol("WM_DELETE_WINDOW", close)

    cache = {"t": 0.0}

    status_copy = {
        "waiting": ("Waiting for data", "Waiting for the first hardware sample.",
                    "در انتظار داده", "در انتظار اولین نمونه سخت‌افزار"),
        "stale": ("Data delayed", "Readings are delayed. Values below are from the last sample.",
                  "داده با تأخیر", "مقادیر زیر از آخرین نمونه هستند."),
        "throttling": ("Thermal alert", "Heat-related throttling detected.",
                       "هشدار دما", "افت عملکرد ناشی از گرما شناسایی شد."),
        "hot": ("High temperature", "A measured temperature meets the configured hot threshold.",
                "دمای بالا", "دمای اندازه‌گیری‌شده به آستانه بالای تنظیم‌شده رسیده است."),
        "memory": ("High memory use", "Memory use meets the configured RAM alert threshold.",
                   "فشار حافظه", "مصرف حافظه به آستانه تنظیم‌شده رسیده است."),
        "partial": ("Partial data", "Some readings or throttle diagnostics are unavailable.",
                    "داده ناقص", "برخی سنسورها یا اطلاعات افت عملکرد در دسترس نیستند."),
        "warm": ("Warm readings", "A measured temperature meets the configured warm threshold.",
                 "دمای گرم", "دما به آستانه گرم تنظیم‌شده رسیده است."),
        "live": ("Live", "Recent telemetry: no configured temperature or memory warning detected.",
                 "زنده", "پایش تازه؛ هشدار دما یا حافظه مشاهده نشد."),
    }

    def set_banner(d, timestamp, now):
        key, tone, age = dashboard_status(d, timestamp, now, cfg)
        copy = status_copy[key]
        title, detail = copy[2:] if is_rtl() else copy[:2]
        if key == "throttling":
            details = [tt("thr_"+part) for part in ("cpu", "gpu") if d.get(part+"_thr")]
            detail = " • ".join(details) or detail
        color = C[tone]
        tint = blend(color, C["card"], 0.13)
        settext(ban_lbl, detail, ch=80)
        ban.config(bg=tint)
        ban_lbl.config(bg=tint, fg=color)
        settext(status_pill, ("● " if key == "live" else "") + title)
        status_pill.config(bg=tint, fg=color)
        uptime = (d or {}).get("uptime")
        parts = []
        if uptime is not None:
            parts.append(f"{tt('uptime')}: {fmt_uptime(uptime)}")
        if age is not None:
            since = time.strftime("%H:%M:%S", time.localtime(timestamp))
            parts.append(("آخرین نمونه: " if is_rtl() else "Last sample: ") + since)
        settext(intro_meta, "  ·  ".join(parts) or tt("no_data_yet"))
        return key

    def device_state(temp):
        if temp is None:
            return ("ناموجود" if is_rtl() else "Unavailable"), C["muted"]
        if temp >= cfg["color_hot"]:
            return ("بالا" if is_rtl() else "High"), C["bad"]
        if temp >= cfg["color_warm"]:
            return ("گرم" if is_rtl() else "Warm"), C["warn"]
        return ("عادی" if is_rtl() else "Below warm limit"), C["good"]

    def update_system(d, timestamp, fresh):
        none = [(tt("none"), "--")]
        ram = d["ram"]
        if ram:
            col_ = usage_color(ram["pct"])
            ram_big.config(text=f'{ram["pct"]:.0f}%', fg=col_)
            ram_bar.set(ram["pct"] / 100.0, col_)
            set_ram_overview_gauge(ram["pct"], C["ram"] if ram["pct"] < 75 else col_)
            ram_identity.config(text=rtl(f"{fmt_gb(ram['total'])} " + ("حافظه نصب‌شده" if is_rtl() else "total memory")))
            ram_overview_value.config(text=fmt_gb(ram["used"]))
            ram_overview_caption.config(text=rtl(tt("ram_used")))
            ram_overview_kv.set([
                (tt("ram_avail"), fmt_gb(ram["total"] - ram["used"])),
                (tt("ram_commit"), f'{fmt_gb(ram["commit_used"])} / {fmt_gb(ram["commit_total"])}'),
            ])
            ram_kv.set([
                (tt("ram_used"), fmt_gb(ram["used"])),
                (tt("ram_avail"), fmt_gb(ram["total"] - ram["used"])),
                (tt("ram_commit"), f'{fmt_gb(ram["commit_used"])} / {fmt_gb(ram["commit_total"])}'),
            ])
        else:
            set_ram_overview_gauge(None, C["muted"])
            ram_identity.config(text=rtl(tt("no_data_yet")))
            ram_overview_value.config(text="—")
            ram_overview_caption.config(text=rtl(tt("ram_used")))
            ram_big.config(text="--", fg=C["muted"])
            ram_bar.set(0)
            ram_overview_kv.set(none)
            ram_kv.set(none)

        items = []
        for v in d["drives"]:
            pct = v["used"] / v["total"] * 100 if v["total"] else 0
            color = C["bad"] if pct >= 90 else (C["warn"] if pct >= 75 else C["accent"])
            items.append((v["name"], f'{pct:.0f}%  ·  {fmt_gb(v["used"])} / {fmt_gb(v["total"])}',
                          pct / 100.0, color))
        if not items:
            items.append((tt("none"), "—", 0, C["muted"]))
        drv_list.set(items)
        overview_drive_list.set(items)
        valid_drives = [v for v in d["drives"] if v["total"] > 0]
        if valid_drives:
            fullest = max(valid_drives, key=lambda v: v["used"]/v["total"])
            percent = fullest["used"]/fullest["total"]*100
            caption = (f"{fullest['name']}  ·  {percent:.0f}%" +
                       (" پر" if is_rtl() else " full"))
            drive_summary.config(text=rtl(caption), fg=C["bad"] if percent >= 90 else C["warn"] if percent >= 75 else C["text"])
        else:
            drive_summary.config(text=rtl(tt("none")), fg=C["muted"])

        items = []
        for s in d["storage"]:
            parts = []
            if s["temp"]:
                parts.append(fmt_t(s["temp"]))
            if s["activity"] is not None:
                parts.append(f'{s["activity"]:.0f}%')
            if s["life"] is not None:
                parts.append(f'♥ {s["life"]:.0f}%')
            items.append((short(s["name"], 24), "  ·  ".join(parts) or "--"))
        dsk_kv.set(items or none)

        network = active_network(d.get("net"))
        if network:
            name, down, up = network
            net_name.config(text=name)
            net_kv.set([(tt("net_down"), "↓ " + fmt_rate(down)),
                        (tt("net_up"), "↑ " + fmt_rate(up))])
            overview_net_name.config(text=name)
        else:
            down = up = None
            net_name.config(text=rtl(tt("none")))
            net_kv.set(none)
            if network_trend.adapter and network_trend.samples:
                suffix = " (ناموجود)" if is_rtl() else " (unavailable)"
                overview_net_name.config(text=rtl(network_trend.adapter + suffix))
            else:
                overview_net_name.config(text=rtl(tt("none")))
        for key, rate in (("down", down), ("up", up)):
            rate_labels[key].config(text=fmt_rate(rate), fg=C["text"] if rate is not None else C["muted"])
        if network_trend.update(timestamp, network, cfg.get("interval")):
            network_chart.set_samples(network_trend.samples)

        fan_rows = [(fan_label(name), f"{rpm:.0f} RPM")
                    for name, rpm in d["rpms"][:3] if rpm is not None]
        if d.get("gpu_rpm") is not None:
            fan_rows.append(("GPU", f'{d["gpu_rpm"]:.0f} RPM'))
        overview_fan_kv.set(fan_rows or none)
        available_rpms = [rpm for _, rpm in d.get("rpms", []) if rpm is not None]
        if d.get("gpu_rpm") is not None:
            available_rpms.append(d["gpu_rpm"])
        # Animate from the fastest real fan sensor; no sensor means inactive.
        fastest = max(available_rpms) if available_rpms else None
        fan_summary.config(
            text=(f"{fastest:.0f} RPM" if fastest is not None else rtl(tt("none"))),
            fg=C["text"] if fastest is not None else C["muted"],
        )
        set_fan_animation(fastest if fresh else None)

        items = []
        if d["uptime"] is not None:
            items.append((tt("uptime"), fmt_uptime(d["uptime"])))
        b = d["battery"]
        if b and b.get("level") is not None:
            txt = f'{b["level"]:.0f}%'
            if b.get("rate") is not None:
                txt += f'  ({b["rate"]:+.0f} W)'
            items.append((tt("battery"), txt))
        for n, v in d["board_temps"][:4]:
            items.append((short(n, 22), fmt_t(v)))
        sys_kv.set(items or none)


    def refresh():
        refresh_job["id"] = None
        if not _alive(win):
            return
        d, pts = snapshot()
        last["pts"] = pts
        timestamp = pts[-1][0] if pts else None
        status_key = set_banner(d, timestamp, time.time())
        if d:
            refresh_fan_targets(d)


            cpu_c["name"].config(text=d["names"]["cpu"] or rtl(tt("none")))
            cpu_c["temp"].config(text=fmt_t(d["cpu"]), fg=ui_temp_color(d["cpu"]))
            ld = d["cpu_load"]
            label, color = device_state(d["cpu"])
            cpu_c["load"].config(text=rtl(label), fg=color)
            cpu_c["gauge"](ld, cpu_c["color"], d["cpu"], ui_temp_color(d["cpu"]))
            items = []
            if d["cpu_power"] is not None:
                items.append((tt("power"), f'{d["cpu_power"]:.0f} W'))
            if d["cpu_clock"]:
                items.append((tt("clock"), f'{d["cpu_clock"] / 1000:.2f} GHz'))
            for n, v in d["rpms"][:3]:
                items.append((fan_label(n), f"{v:.0f} RPM"))
            cpu_c["kv"].set(items or [(tt("none"), "—")])

            gpu_c["name"].config(text=d["names"]["gpu"] or rtl(tt("none")))
            gpu_c["temp"].config(text=fmt_t(d["gpu"]), fg=ui_temp_color(d["gpu"]))
            ld = d["gpu_load"]
            label, color = device_state(d["gpu"])
            gpu_c["load"].config(text=rtl(label), fg=color)
            gpu_c["gauge"](ld, gpu_c["color"], d["gpu"], ui_temp_color(d["gpu"]))
            items = []
            if d["gpu_power"] is not None:
                items.append((tt("power"), f'{d["gpu_power"]:.0f} W'))
            if d["gpu_clock"]:
                items.append((tt("clock"), f'{d["gpu_clock"]:.0f} MHz'))
            if d["gpu_hotspot"] is not None:
                items.append((tt("hotspot"), fmt_t(d["gpu_hotspot"])))
            if d["vram_used"] is not None and d["vram_total"]:
                items.append((tt("vram"), f'{d["vram_used"]:.0f}/{d["vram_total"]:.0f} MB'))
            if d["gpu_fan"] is not None:
                txt = f'{d["gpu_fan"]:.0f}%'
                if d["gpu_rpm"] is not None:
                    txt += f' ({d["gpu_rpm"]:.0f} RPM)'
                items.append((tt("fan"), txt))
            gpu_c["kv"].set(items or [(tt("none"), "—")])

            update_system(d, timestamp, status_key not in ("waiting", "stale"))

            sensor_update(d.get("sensors", []))


        if v_tab.get() == "overview":
            update_chart(pts)
        if time.time() - cache["t"] > 300:
            health_result = compute_health(read_history()) if cfg["health"]["enabled"] else None
            render_health(hbody, health_result)
            render_health(health_body, health_result)
            cache["t"] = time.time()

        if v_tab.get() == "process":
            process_update()

        refresh_job["id"] = win.after(1000, refresh)

    refresh()



def set_scale(value):
    global SCALE
    SCALE = value
