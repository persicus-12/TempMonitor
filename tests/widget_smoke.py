"""Run as a standalone script from the project root with PYTHONPATH set to it."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import sys
import tkinter as tk
from PIL import Image, ImageDraw, ImageFont

sys.modules["tempmonitor.bootstrap"] = SimpleNamespace(
    Computer=None, Image=Image, ImageDraw=ImageDraw, ImageFont=ImageFont
)
from tempmonitor.config import settings
from tempmonitor.ui import windows, widget


def event(x, y):
    return SimpleNamespace(x=x, y=y, x_root=x, y_root=y)


with TemporaryDirectory() as folder:
    settings.CONFIG_FILE = str(Path(folder) / "config.json")
    root = windows.root = tk.Tk()
    root.withdraw()
    errors = []
    root.report_callback_exception = lambda *args: errors.append(args)
    windows.apply_theme()
    overlay = widget.FloatingWidget(root, windows, lambda: None)
    assert widget.readings({})["ram"] == (None, None)
    data = dict(
        cpu=65,
        cpu_load=0,
        gpu=63,
        gpu_load=100,
        ram=dict(pct=42),
        sensors=[
            dict(category=k, sensor_type="Temperature", value=t)
            for k, t in [("ram", None), ("ram", 40), ("ram", 47), ("gpu", 90)]
        ],
    )
    assert widget.readings(data)["ram"] == (47, 42)
    widget.state["data"] = data
    widget.hist.append((1, 65, 63))
    overlay.toggle()
    root.update()
    assert overlay.win.overrideredirect()
    overlay.press(event(80, 60))
    overlay.move(event(-20, 110))
    overlay.release(event(-20, 110))
    assert overlay.options["y"] == 120
    x, y = overlay.photo.width() - 8, overlay.photo.height() - 8
    overlay.press(event(x, y))
    overlay.move(event(x + 32, y))
    overlay.release(event(x + 32, y))
    assert overlay.photo.width() == 364
    overlay.change("expanded", False)
    overlay.change("gpu", False)
    overlay.change("opacity", 70)
    settings.cfg.update(lang="fa", unit="F", theme="light")
    windows.apply_theme()
    overlay.paint()
    assert overlay.photo.height() < 160
    widget.state["data"] = None  # Main window waiting for its first full snapshot
    overlay.open_monitor(event(50, 60))
    root.update()
    assert windows.monitor_win.winfo_exists()
    overlay.hide()
    assert windows.monitor_win.winfo_exists() and not overlay.options["visible"]
    overlay.show()
    settings.load_config()
    assert settings.cfg["widget"] == overlay.options
    overlay.hide()
    assert not overlay.job and not overlay.pending
    root.destroy()
    assert not errors, errors
    print("Widget smoke test passed")
