"""Application lifecycle and background monitoring orchestration."""
import os, sys, threading, time, traceback, queue
from . import bootstrap
from .bootstrap import tk
import pystray
from .constants import CONFIG_FILE, log_error
from .config.settings import cfg, load_config, save_config
from .hardware import collector
from .hardware.collector import read_all, init_hardware
from .monitoring.tracker import tracker, build_tooltip
from .presentation import make_icon
from .localization.text import temp_color, icon_num
from .localization.text import tt
from .shared import stop_event, state_lock, state, hist, icons, ui_q
from .storage.history import prune_history
from .tray import build_menu, refresh_menus
from .ui import windows as ui
from .ui.widget import FloatingWidget


# new
from .hardware.process_collector import ProcessCollector

# new def

process_collector = ProcessCollector(top_n=6)
_worker_threads = []

def _monitor_interval():
    """Return a safe polling interval even if runtime config is corrupted."""
    try:
        value = cfg.get("interval", 2)
        if isinstance(value, bool):
            raise ValueError("boolean interval")
        return max(1, min(10, int(value)))
    except (TypeError, ValueError, OverflowError):
        log_error("Invalid runtime monitoring interval; falling back to 2 seconds.")
        return 2


def process_monitor_loop():
    last_err = None

    while not stop_event.is_set():
        try:
            data = process_collector.collect()

            with state_lock:
                state["process"] = data

            last_err = None

        except Exception:
            err = traceback.format_exc()
            if err != last_err:
                log_error(err)
                last_err = err

        stop_event.wait(_monitor_interval())

def monitor_loop():
    last_err = None
    while not stop_event.is_set():
        try:
            started = time.perf_counter()
            d = read_all()
            d["fan_curve_status"] = collector.apply_fan_curve(d)
            d["collection_ms"] = (time.perf_counter() - started) * 1000.0
            now = time.time()
            tracker.evaluate(d, now)
            with state_lock:
                state["data"] = d
                hist.append((now, d["cpu"], d["gpu"]))
            for ic, key, label in ((icons[0], "cpu", "CPU"), (icons[1], "gpu", "GPU")):
                ic.icon = make_icon(icon_num(d[key]), temp_color(d[key]), label, warn=d[f"{key}_thr"])
                ic.title = build_tooltip(key, d)
        except Exception:
            err = traceback.format_exc()
            if err != last_err:
                log_error(err)
                last_err = err
        stop_event.wait(_monitor_interval())

def poll_queue(widget):
    try:
        while True:
            cmd = ui_q.get_nowait()
            if cmd == "monitor": ui.open_monitor()
            elif cmd == "widget": widget.toggle()
            elif cmd == "settings": ui.open_settings()
            elif cmd == "menus":
                refresh_menus(); rebuild_windows()
            elif cmd == "theme":
                ui.apply_theme()
                refresh_menus()
                rebuild_windows()
            elif cmd == "quit":
                ui.root.quit(); return
    except queue.Empty:
        pass
    except Exception:
        log_error(traceback.format_exc())
    ui.root.after(150, poll_queue, widget)

def rebuild_windows():
    was_m, was_s = ui._alive(ui.monitor_win), ui._alive(ui.settings_win)
    if was_m: ui.monitor_win.destroy()
    if was_s: ui.settings_win.destroy()
    if was_m: ui.open_monitor()
    if was_s: ui.open_settings()

def shutdown():
    stop_event.set()
    for ic in icons:
        try:
            ic.stop()
        except Exception:
            log_error(traceback.format_exc())

    # Workers must stop using the hardware collector before it is closed.
    current = threading.current_thread()
    for worker in _worker_threads:
        if worker is not current and worker.is_alive():
            worker.join(timeout=5.0)
            if worker.is_alive():
                log_error(f"Background worker did not stop within 5 seconds: {worker.name}")

    hardware_worker_alive = any(
        worker.name == "HardwareMonitor" and worker.is_alive()
        for worker in _worker_threads
    )
    try:
        if not hardware_worker_alive:
            collector.restore_fan_defaults()
    except Exception:
        log_error(traceback.format_exc())
    try:
        if collector.pc is not None and not hardware_worker_alive:
            collector.pc.Close()
            collector.pc = None
    except Exception:
        log_error(traceback.format_exc())

def main():
    load_config()
    if not os.path.exists(CONFIG_FILE): save_config()
    ui.apply_theme()
    prune_history()
    ui.root = tk.Tk()
    ui.root.withdraw()
    try: ui.set_scale(max(1.0, ui.root.winfo_fpixels("1i") / 96.0))
    except Exception: ui.set_scale(1.0)
    try: init_hardware()
    except Exception:
        raise RuntimeError("Hardware monitoring could not initialize.")
    for name, label in (("cpu", "CPU"), ("gpu", "GPU")):
        icons.append(pystray.Icon(name, make_icon("--", (90, 90, 90), label), label, menu=build_menu()))
    for ic in icons: ic.run_detached()
    for target, name in (
        (monitor_loop, "HardwareMonitor"),
        (process_monitor_loop, "ProcessMonitor"),
    ):
        worker = threading.Thread(target=target, daemon=True, name=name)
        _worker_threads.append(worker)
        worker.start()
    widget = FloatingWidget(ui.root, ui, refresh_menus)
    ui.root.after(150, poll_queue, widget)
    if cfg["widget"]["visible"]:
        ui.root.after_idle(widget.show)
    ui.root.mainloop()
    shutdown()
