"""Standalone Tk smoke test. From the project root on a virtual display run
PYTHONPATH=. python tests/ui_smoke.py 1.25 fa light
Requires a 1920 x 1080 display at the largest tested scale of 1.5.
"""

from pathlib import Path
from tempfile import TemporaryDirectory
import sys, time, types, tkinter as tk
from PIL import Image, ImageDraw, ImageFont

sys.modules["tempmonitor.bootstrap"] = types.SimpleNamespace(
    Computer=None, Image=Image, ImageDraw=ImageDraw, ImageFont=ImageFont
)
from tempmonitor.ui import windows as w

root = w.root = tk.Tk()
root.withdraw()
errors = []
root.report_callback_exception = lambda *args: errors.append(args)
scale = float(sys.argv[1])
root.tk.call("tk", "scaling", scale * 96 / 72)
w.set_scale(scale)
lang = sys.argv[2]
w.cfg.update(theme=sys.argv[3], lang=lang, monitor_geometry="")
w.apply_theme()
w.save_config = lambda: True
d = dict.fromkeys("gpu_hotspot gpu_fan gpu_rpm battery gpu_thr cpu_thr".split())
d.update(
    cpu=64,
    gpu=51,
    cpu_load=48,
    gpu_load=100,
    cpu_clock=4250,
    gpu_clock=2300,
    cpu_power=60,
    gpu_power=89,
    names=dict(
        cpu="AMD Ryzen 9 7950X 16-Core Processor",
        gpu="NVIDIA GeForce RTX 4070 Ti SUPER",
    ),
    rpms=[("CPU Fan", 1320)],
    ram=dict(pct=42, used=13.4, total=32, commit_used=16, commit_total=48),
    net=[dict(name="Ethernet", up=42000, down=2300000)],
    drives=[dict(name="C:", used=630, total=1000)],
    storage=[],
    board_temps=[],
    uptime=4500,
    vram_used=3012,
    vram_total=8192,
    sensors=[
        dict(
            id="cpu",
            category="cpu",
            name="Package",
            hardware_name="AMD",
            sensor_type="Temperature",
            value=64,
            unit="°C",
        )
    ],
)
w.state["data"] = d
import math

w.hist.extend(
    (
        time.time() - 600 + i * 2,
        60 + 4 * math.sin(i / 9) + 2 * math.cos(i / 2),
        48 + 6 * math.cos(i / 16) + math.sin(i),
    )
    for i in range(301)
)
proc = dict(
    name="Example.exe", pid=35, cpu_percent=14, memory_mb=320, risk_level="Normal"
)
w.state["process"] = dict(
    processes=[proc],
    top_cpu=[proc],
    top_memory=[proc],
    top_disk=[proc],
    process_count=1,
)
w.open_monitor()
win = w.monitor_win
win.deiconify()
root.update()


def children(parent):
    for c in parent.winfo_children():
        yield c
        yield from children(c)


def check_events():
    root.update()
    if errors:
        raise errors[0][1]


nav = next(c for c in children(win) if isinstance(c, w.SidebarNav))
menu_button = next(
    c for c in children(win)
    if isinstance(c, tk.Label) and c.cget("text") == "☰"
)
# Stage 6.2: check actual event delivery, animation completion, and placement.
def settle(ms=250):
    until = time.monotonic() + ms/1000
    while time.monotonic() < until:
        check_events()
        time.sleep(.01)
    check_events()


drawer = nav.master.master.master
drawer_canvas = nav.master.master
assert drawer.winfo_name() == "navigation_drawer"
assert win.winfo_ismapped()
assert drawer.winfo_manager() == ""
assert bool(menu_button.bind("<Button-1>"))
assert win.bind("<Control-m>")
menu_button.event_generate("<Button-1>", x=5, y=5)
settle()
assert drawer.winfo_manager() == "place"
assert menu_button.cget("text") == "×"
expected_x = drawer.master.winfo_width()-drawer.winfo_width() if lang=="fa" else 0
assert abs(drawer.winfo_x()-expected_x) <= 2
next(b for b, key in nav.btns if key == "system").event_generate("<Button-1>", x=5, y=5)
settle()
assert nav.var.get() == "system"
assert drawer.winfo_manager() == ""
menu_button.event_generate("<Button-1>", x=5, y=5)
settle()
win.focus_force()
win.event_generate("<Escape>")
settle()
assert drawer.winfo_manager() == ""

# Return to overview, exercise real network sample and status refresh.
nav.var.set("overview")
check_events()
network_chart = next(c for c in children(win) if isinstance(c, w.NetworkChart))
assert network_chart.samples[-1][1:] == (2300000, 42000)
d["net"] = [dict(name="Ethernet", up=None, down=0)]
w.hist.append((time.time(), d["cpu"], d["gpu"]))
settle(1250)
assert network_chart.samples[-1][1:] == (0, None)

# Stage 6.3.1: Apply preferences on the same live dashboard, including
# hiding the packed trends panel and going back from compact mode.
def press(label):
    label.event_generate("<ButtonPress-1>", x=5, y=5)
    label.event_generate("<ButtonRelease-1>", x=5, y=5)
    settle()

customize_text = w.rtl("Customize" if lang != "fa" else "شخصی‌سازی")
apply_text = w.rtl("Apply" if lang != "fa" else "اعمال")
customize = next(c for c in children(drawer) if isinstance(c, tk.Label)
                 and c.cget("text") == customize_text)
settings_action = next(c for c in children(drawer) if isinstance(c, tk.Label)
                       and c.cget("text") == w.rtl(w.tt("btn_settings")))
close_action = next(c for c in children(drawer) if isinstance(c, tk.Label)
                    and c.cget("text") == w.rtl(w.tt("btn_close")))
assert customize.master is settings_action.master is close_action.master
assert customize.master.winfo_name() == "application_actions"
assert not customize.winfo_ismapped()
for label in (customize_text, w.rtl(w.tt("btn_settings")), w.rtl(w.tt("btn_close"))):
    assert len([c for c in children(win) if isinstance(c, tk.Label)
                and c.cget("text") == label]) == 1
gauges = [c for c in children(win) if isinstance(c, tk.Canvas)
          and c.winfo_width() == w.sc(116)]
gpu_card = gauges[1].master.master.master
chart_selector = next(c for c in children(win) if isinstance(c, w.Segmented)
                      and any(value == "10m" for _, value in c.btns))
trends_card = chart_selector.master.master.master
samples_before = tuple(network_chart.samples)
main_window = w.monitor_win

def open_menu_action(action):
    menu_button.event_generate("<Button-1>", x=5, y=5)
    settle()
    assert drawer.winfo_manager() == "place"
    # Focus reveals hidden menu commands even when the drawer must scroll.
    w.ensure_visible(drawer_canvas, nav.master, action)
    settle()
    assert action.winfo_rooty() >= drawer_canvas.winfo_rooty() - 2
    assert action.winfo_rooty() + action.winfo_height() <= drawer_canvas.winfo_rooty() + drawer_canvas.winfo_height() + 2
    press(action)

def open_customize():
    open_menu_action(customize)
    assert drawer.winfo_manager() == ""
    dialog = next(c for c in win.winfo_children() if isinstance(c, tk.Toplevel))
    return dialog

def set_customize(dialog, hidden=(), size="standard", mode="expanded", accent="cyan"):
    toggles = [c for c in children(dialog) if isinstance(c, w.Toggle)]
    assert len(toggles) == 7
    for i, key in enumerate(("cpu","gpu","ram","storage","cooling","network","trends")):
        toggles[i].var.set(key not in hidden)
    segments = [c for c in children(dialog) if isinstance(c, w.Segmented)]
    assert len(segments) == 3
    for segment, value in zip(segments, (size, mode, accent)):
        segment.var.set(value)
    apply_label = next(c for c in children(dialog) if isinstance(c, tk.Label)
                       and c.cget("text") == apply_text)
    press(apply_label)

dialog = open_customize()
set_customize(dialog, ("gpu","trends"), "large", "compact", "violet")
assert w.monitor_win is main_window and main_window.winfo_exists()
assert network_chart.winfo_exists() and tuple(network_chart.samples) == samples_before
assert not gpu_card.winfo_manager()
assert not trends_card.winfo_manager()
assert not customize.winfo_ismapped()
assert w.C["accent"] == ("#6C42B5" if sys.argv[3]=="light" else "#B69CFF")
# Changing the main size cannot accidentally reveal hidden panels.
win.geometry(f"{int(760*scale)}x{int(600*scale)}+0+0")
settle()
assert not gpu_card.winfo_manager() and not trends_card.winfo_manager()
dialog = open_customize()
set_customize(dialog, ("cpu","gpu","ram","storage","cooling","network","trends"),
              "compact", "compact", "amber")
assert not customize.winfo_ismapped()
assert not trends_card.winfo_manager()
assert w.monitor_win is main_window
dialog = open_customize()
set_customize(dialog)
assert gpu_card.winfo_manager() == "grid"
assert trends_card.winfo_manager() == "pack"
assert w.monitor_win is main_window and network_chart.winfo_exists()
assert w.C["accent"] == ("#205DBB" if sys.argv[3]=="light" else "#8DBAFF")
assert not errors

for width in (1130, 760, 480):
    win.geometry(
        f"{int(width * scale)}x{int(min((430 if width == 480 else 870) * scale, 1000))}+0+0"
    )
    root.update()
    for b, key in nav.btns:
        nav.var.set(key)
        check_events()
        if key == "sensors":
            export = next(
                c
                for c in children(win)
                if isinstance(c, tk.Button)
                and c["text"] == w.rtl(w.tt("sensor_export_csv"))
            )
            assert export.winfo_ismapped()
            assert export.winfo_rooty() + export.winfo_height() <= win.winfo_height()
        if key == "overview":
            panels = [
                c.master.master.master
                for c in children(win)
                if isinstance(c, tk.Canvas) and c.winfo_width() == w.sc(116)
            ]
            assert (
                len({c.winfo_rooty() for c in panels})
                == {1130: 1, 760: 2, 480: 3}[width]
            )
open_menu_action(settings_action)
assert drawer.winfo_manager() == ""
assert w._alive(w.settings_win)
check_events()
print("OK")
from tkinter import ttk

w.settings_win.destroy()
nav.var.set("process")
root.update()
trees = [c for c in children(win) if isinstance(c, ttk.Treeview)]
tree = next(c for c in trees if c["style"] == "Process.Treeview")
tree.selection_set("35")
tree.focus_force()
root.update()
tree.event_generate("<Return>")
root.update()
details = next(c for c in children(win) if isinstance(c, tk.Toplevel))
check_events()
details.destroy()
entry = next(
    c
    for c in children(win)
    if isinstance(c, tk.Entry)
    and c.winfo_rooty() > 0
    and c.winfo_class() == "Entry"
    and not c.get()
)
entry.insert(0, "xxx")
assert not tree.exists("35")
entry.delete(0, "end")
assert tree.exists("35")
nav.var.set("sensors")
root.update()
import tempmonitor.config.settings as settings

settings.save_config = lambda: None
w.cfg["custom_sensor_categories"] = [dict(id="abc", name="Thermals", sensor_ids=[])]


def click(container, key):
    next(
        c
        for c in children(container)
        if isinstance(c, tk.Button) and c["text"] == w.rtl(w.tt(key))
    ).invoke()


click(win, "sensor_manage_custom")
root.update()
mgr = next(c for c in children(win) if isinstance(c, tk.Toplevel))
cats, avail, assigned = [c for c in children(mgr) if isinstance(c, tk.Listbox)]
cats.selection_set(0)
cats.event_generate("<<ListboxSelect>>")
root.update()
avail.selection_set(0)
d["cpu_load"] = 96
root.after(1300, root.quit)
root.mainloop()
assert avail.curselection()
click(mgr, "sensor_custom_add")
assert assigned.size() == 1
check_events()
assigned.selection_set(0)
click(mgr, "sensor_custom_remove")
assert assigned.size() == 0
click(mgr, "btn_close")
import tkinter.filedialog

tmp = TemporaryDirectory()
output = Path(tmp.name) / "readings.csv"
tkinter.filedialog.asksaveasfilename = lambda **kw: str(output)
click(win, "sensor_export_csv")
assert "Package" in output.read_text(encoding="utf-8-sig")
d.update(ram=None, rpms=[], net=[], drives=[], sensors=[], cpu=None, gpu=None)
w.hist.append((time.time()-30, None, None))
nav.var.set("overview")
root.after(1100, root.quit)
root.mainloop()
delayed = w.rtl("داده با تأخیر" if lang == "fa" else "Data delayed")
assert any(isinstance(c, tk.Label) and c.cget("text") == delayed for c in children(win))
if errors:
    raise errors[0][1]
print("interactions passed")

# Close from the menu at minimum size, preserving the tray/background process.
open_menu_action(close_action)
assert not w._alive(win)
assert not w.stop_event.is_set()
settle(1250)
# Programmatic destruction remains supported by theme/locale changes.
w.open_monitor()
settle()
w.monitor_win.destroy()
settle(1250)
root.destroy()
tmp.cleanup()
