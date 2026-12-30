"""Tray-controlled hardware overlay. Only reads published monitor snapshots."""

import os
import tkinter as tk
from functools import lru_cache
from itertools import islice
from PIL import Image, ImageDraw, ImageFont, ImageTk
from ..config.settings import cfg, save_config
from ..localization.text import fmt_t, rtl, tt
from ..shared import state_lock, state, hist
from .personalization import themed_palette

DEVICES = ("cpu", "gpu", "ram")
METRICS = ("temperature", "usage")
KEY = "#010203"


def readings(data):
    memory = data.get("ram") or {}
    ram_temp = max(
        (
            s["value"]
            for s in data.get("sensors", ())
            if s.get("category") == "ram"
            and s.get("sensor_type") == "Temperature"
            and s.get("value") is not None
        ),
        default=None,
    )
    return {
        "cpu": (data.get("cpu"), data.get("cpu_load")),
        "gpu": (data.get("gpu"), data.get("gpu_load")),
        "ram": (ram_temp, memory.get("pct")),
    }


@lru_cache(maxsize=24)
def font(size, bold):
    name = "seguisb.ttf" if bold else "segoeui.ttf"
    try:
        return ImageFont.truetype(
            os.path.join(os.getenv("WINDIR", "C:/Windows"), "Fonts", name), size
        )
    except OSError:
        try:
            return ImageFont.truetype(
                "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size
            )
        except OSError:
            try:
                return ImageFont.load_default(size=size)
            except TypeError:  # Pillow 10.0
                return ImageFont.load_default()


def dimensions(options):
    expanded = options["expanded"]
    start, step = (103, 60) if expanded else (36, 40)
    return start, step, start + step * sum(options[k] for k in DEVICES) + 10


def render(options, width, values, points, dark, accent="cyan"):
    """Render at double resolution for smooth glass edges and small round gauges."""
    start, step, height = dimensions(options)
    scale = width / 320

    def p(v):
        return round(v * scale * 2)

    def coords(*args):
        return tuple(map(p, args))

    colors = themed_palette(dark, accent)
    text, muted, track, edge = (colors[k] for k in ("text", "muted", "track", "gloss"))
    cool, warm, hot, mint = (colors[k] for k in ("cpu", "warn", "bad", "gpu"))
    surface = Image.new("RGB", (p(320), p(height)))
    draw = ImageDraw.Draw(surface)
    top, bottom = (
        ((38, 53, 74), (11, 17, 27)) if dark else ((255, 255, 255), (237, 242, 249))
    )
    for y in range(surface.height):
        f = (1 - y / surface.height) ** 3
        draw.line(
            (0, y, surface.width, y),
            fill=tuple(round(a * f + b * (1 - f)) for a, b in zip(top, bottom)),
        )
    draw = ImageDraw.Draw(surface, "RGBA")

    def line(*xy, color=muted, thick=1.6):
        draw.line(coords(*xy), fill=color, width=max(1, p(thick)), joint="curve")

    def label(x, y, s, size, color=text, bold=False, anchor="lm"):
        draw.text(coords(x, y), s, font=font(p(size), bold), fill=color, anchor=anchor)

    def dot(x, y, r, color):
        draw.ellipse(coords(x - r, y - r, x + r, y + r), fill=color)

    draw.rounded_rectangle(
        coords(1, 1, 319, height - 1), radius=p(18), outline=edge, width=p(1)
    )
    line(18, 2, 302, 2, color=(255, 255, 255, 68), thick=1)
    line(15, 20, 20, 20, 23, 13, 28, 26, 32, 18, 37, 18, color=colors["accent"], thick=2)
    label(45, 19, "TempMonitor", 14, bold=True)
    for x in (228, 233, 238):
        dot(x, 19, 1.5, muted)
    delta = 3 if options["expanded"] else -3
    line(257, 19 + delta, 263, 19 - delta, 269, 19 + delta)
    line(289, 15, 298, 24)
    line(289, 24, 298, 15)
    if options["expanded"]:
        draw.rounded_rectangle(
            coords(8, 37, 312, 98),
            radius=p(11),
            fill=(0, 5, 20, 65) if dark else (255, 255, 255, 145),
        )
        series = [
            (i, k, c)
            for i, k, c in [(1, "cpu", cool), (2, "gpu", mint)]
            if options[k] and options["temperature"]
        ]
        samples = [row[i] for row in points for i, _, _ in series if row[i] is not None]
        if series:
            for n, (i, k, color) in enumerate(series):
                dot(22 + n * 57, 52, 3, color)
                label(30 + n * 57, 52, k.upper(), 11, muted, True)
            label(298, 52, "°" + cfg["unit"], 12, muted, True, "rm")
            line(20, 88, 298, 88, color=track, thick=1)
            if samples:
                lo = min(samples) - 2
                span = max(samples) + 2 - lo
                for i, k, color in series:
                    prev = None
                    for j, row in enumerate(points):
                        if row[i] is None:
                            prev = None
                            continue
                        xy = (
                            298 - (len(points) - 1 - j) * 278 / 59,
                            88 - 24 * (row[i] - lo) / span,
                        )
                        if prev:
                            line(*prev, *xy, color=color, thick=1.8)
                        prev = xy
                    if prev:
                        dot(*prev, 2.7, color)
            else:
                label(160, 75, "—", 15, muted, anchor="mm")
        else:
            label(
                20,
                67,
                rtl(tt("usage" if options["usage"] else "temp")),
                13,
                muted,
                True,
            )
            active = [
                v[1 if options["usage"] else 0] for k, v in values.items() if options[k]
            ]
            peak = max((v for v in active if v is not None), default=None)
            label(
                298,
                67,
                "—"
                if peak is None
                else (f"{peak:.0f}%" if options["usage"] else fmt_t(peak)),
                22,
                text,
                True,
                "rm",
            )
            label(175, 67, "MAX", 11, muted, True)
    fields = [i for i, k in enumerate(METRICS) if options[k]]
    for n, key in enumerate(k for k in DEVICES if options[k]):
        y = start + step * n
        mid = y + (step - 5) / 2
        draw.rounded_rectangle(
            coords(8, y, 312, y + step - 5),
            radius=p(11),
            fill=(4, 9, 21, 85) if dark else (255, 255, 255, 179),
            outline=(255, 255, 255, 23) if dark else (255, 255, 255, 225),
            width=p(0.8),
        )
        label(22, mid, key.upper(), 13, muted, True)
        for col, index in enumerate(fields):
            x = 88 + col * 119 if len(fields) == 2 else 176
            value = values[key][index]
            r = 14 if options["expanded"] else 11
            stroke = p(3.6)
            if index:
                color = mint if (value or 0) < 75 else warm if value < 85 else hot
            else:
                color = (
                    cool
                    if (value or 0) < cfg["color_warm"]
                    else warm
                    if value < cfg["color_hot"]
                    else hot
                )
            box = coords(x - r, mid - r, x + r, mid + r)
            draw.ellipse(box, outline=track, width=stroke)
            if value is not None and value > 0:
                draw.arc(
                    box, -90, -90 + min(100, value) * 3.6, fill=color, width=stroke
                )
            s = "—" if value is None else (f"{value:.0f}%" if index else fmt_t(value))
            label(
                x + 21,
                mid,
                s,
                20 if options["expanded"] else 17,
                text if value is not None else muted,
                True,
            )
    for length in (4, 8, 12):
        line(311 - length, height - 6, 311, height - 6 - length, color=muted, thick=1)
    size = (width, round(height * scale))
    result = surface.resize(size, Image.Resampling.LANCZOS)
    mask = Image.new("1", size)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, width - 1, size[1] - 1), radius=round(19 * scale), fill=1
    )
    return Image.composite(result, Image.new("RGB", size, KEY), mask)


class FloatingWidget:
    def __init__(self, root, ui, refresh_menus):
        self.root, self.ui, self.refresh_menus = root, ui, refresh_menus
        self.popup = None
        self.options = cfg["widget"]
        for key, default in (("width", 332), ("opacity", 92)):
            if not isinstance(self.options[key], int):
                self.options[key] = default
        for key in (*DEVICES, *METRICS, "expanded"):
            if not isinstance(self.options[key], bool):
                self.options[key] = True
        self.win = self.job = self.pending = self.drag = None
        for group in (DEVICES, METRICS):
            if not any(self.options[k] for k in group):
                self.options[group[0]] = True

    def toggle(self):
        if self.win:
            self.hide()
        else:
            self.show()

    def show(self):
        if self.win:
            return
        win = self.win = tk.Toplevel(self.root)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        if os.name == "nt":
            win.attributes("-transparentcolor", KEY)
        self.canvas = tk.Label(win, bg=KEY, bd=0, highlightthickness=0, padx=0, pady=0)
        self.canvas.pack(fill="both", expand=True)
        for event, callback in (
            ("<ButtonPress-1>", self.press),
            ("<B1-Motion>", self.move),
            ("<ButtonRelease-1>", self.release),
            ("<Button-3>", self.menu),
            ("<Double-Button-1>", self.open_monitor),
            ("<Motion>", self.cursor),
        ):
            self.canvas.bind(event, callback)
        win.protocol("WM_DELETE_WINDOW", self.hide)
        win.bind("<Escape>", lambda e: self.hide())
        self.signature = None
        self.options["visible"] = True
        self.tick()
        win.deiconify()
        win.lift()
        self.persist()

    def persist(self):
        save_config()
        self.refresh_menus()

    def hide(self):
        if not self.win:
            return
        for job in (self.job, self.pending):
            if job:
                self.root.after_cancel(job)
        self.win.destroy()
        self.popup = None
        self.win = self.job = self.pending = self.drag = self.photo = None
        self.options["visible"] = False
        self.persist()

    def tick(self):
        if not self.win:
            return
        self.paint()
        self.job = self.root.after(1000, self.tick)

    def paint(self):
        if self.pending:
            self.root.after_cancel(self.pending)
            self.pending = None
        if not self.win:
            return
        o = self.options
        with state_lock:
            data = state["data"] or {}
            points = (
                tuple(reversed(list(islice(reversed(hist), 60))))
                if o["expanded"]
                else ()
            )
        dark = self.ui.C["dark"]
        values = readings(data)
        accent = cfg.get("dashboard", {}).get("accent", "cyan")
        signature = (
            values,
            points,
            tuple(o.values()),
            dark,
            accent,
            cfg["unit"],
            cfg["color_warm"],
            cfg["color_hot"],
            cfg["lang"],
        )
        if signature == self.signature:
            return
        width = min(
            self.root.winfo_screenwidth(),
            int((self.root.winfo_screenheight() - 48) * 320 / dimensions(o)[2]),
            self.ui.sc(max(260, min(560, o["width"]))),
        )
        image = render(o, width, values, points, dark, accent)
        self.photo = ImageTk.PhotoImage(image, master=self.win)
        self.canvas.configure(image=self.photo)
        self.win.attributes("-alpha", max(40, min(100, o["opacity"])) / 100)
        self.position(o["x"], o["y"])
        self.signature = signature

    def position(self, x, y):
        w, h = self.photo.width(), self.photo.height()
        right = self.root.winfo_screenwidth() - w
        x = max(0, min(right, x if isinstance(x, int) else right - 24))
        y = max(
            0, min(self.root.winfo_screenheight() - h, y if isinstance(y, int) else 70)
        )
        self.win.geometry(f"{w}x{h}+{x}+{y}")
        self.options.update(x=x, y=y)

    def hit(self, event):
        x = event.x * 320 / self.photo.width()
        y = event.y * 320 / self.photo.width()
        if x > 294 and y > dimensions(self.options)[2] - 24:
            return "resize"
        if y < 36 and x >= 218:
            return "menu" if x < 248 else "expand" if x < 278 else "close"
        return "move"

    def cursor(self, e):
        if self.drag:
            return
        self.canvas.configure(
            cursor={
                "move": "fleur",
                "resize": "size_nw_se" if os.name == "nt" else "bottom_right_corner",
            }.get(self.hit(e), "hand2")
        )

    def press(self, e):
        o = self.options
        self.drag = (self.hit(e), e.x_root, e.y_root, o["x"], o["y"], o["width"])

    def move(self, e):
        if not self.drag:
            return
        action, sx, sy, x, y, width = self.drag
        if action == "move":
            self.position(x + e.x_root - sx, y + e.y_root - sy)
        elif action == "resize":
            self.options["width"] = max(
                260, min(560, width + round((e.x_root - sx) / self.ui.SCALE))
            )
            if not self.pending:
                self.pending = self.root.after(32, self.paint)

    def release(self, e):
        if not self.drag:
            return
        action = self.drag[0]
        self.drag = None
        if action in ("resize", "move"):
            self.paint()
            save_config()
        elif action == self.hit(e):
            if action == "close":
                self.hide()
            elif action == "menu":
                self.menu(e)
            elif action == "expand":
                self.change("expanded", not self.options["expanded"])

    def open_monitor(self, e):
        if self.hit(e) == "move":
            self.drag = None
            self.ui.open_monitor()
        else:
            self.press(e)

    def change(self, key, value):
        self.options[key] = value
        self.paint()
        save_config()

    def menu(self, event):
        o = self.options
        colors = self.ui.C
        style = dict(
            tearoff=False,
            bg=colors["card"],
            fg=colors["text"],
            activebackground=colors["accent"],
            activeforeground=colors["on_accent"],
        )
        if self.popup:
            self.popup.destroy()
        self.popup = menu = tk.Menu(self.win, **style)
        menu.add_command(label=rtl(tt("open")), command=self.ui.open_monitor)

        for group in (("expanded",), DEVICES, METRICS):
            menu.add_separator()
            for key in group:
                label = (
                    key.upper()
                    if key in DEVICES
                    else rtl(tt("temp" if key == "temperature" else key))
                )
                variable = tk.BooleanVar(menu, value=o[key])

                locked = len(group) > 1 and o[key] and sum(o[k] for k in group) == 1
                menu.add_checkbutton(
                    label=label,
                    variable=variable,
                    state="disabled" if locked else "normal",
                    command=lambda k=key, v=variable: self.change(k, v.get()),
                )
        opacity = tk.Menu(menu, **style)
        self.opacity_var = current = tk.IntVar(menu, value=o["opacity"])
        for alpha in (40, 55, 70, 80, 92, 100):
            opacity.add_radiobutton(
                label=f"{alpha}%",
                variable=current,
                value=alpha,
                command=lambda a=alpha: self.change("opacity", a),
            )
        menu.add_cascade(label=rtl(tt("opacity")), menu=opacity)
        menu.add_separator()
        menu.add_command(label=rtl(tt("hide_widget")), command=self.hide)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            if menu.winfo_exists():
                menu.grab_release()
