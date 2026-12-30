"""Third-party and Windows runtime initialization."""
import os, sys, traceback
from .constants import APP_DIR, log_error, initialize_windows

initialize_windows()

try:
    import clr
    import pystray
    from PIL import Image, ImageDraw, ImageFont
    import tkinter as tk
    import tkinter.font as tkfont
    # Frozen releases load only their packaged hardware libraries. Source
    # launches retain the previous development-location fallbacks.
    if getattr(sys, "frozen", False):
        _runtime_dirs = [os.path.join(sys._MEIPASS, "dllfiles")]
    else:
        _runtime_dirs = [
            os.path.join(APP_DIR, "dllfiles"),
            APP_DIR,
            os.path.join(APP_DIR, "_internal", "dllfiles"),
            os.path.join(APP_DIR, "_internal"),
        ]
    # Remove duplicate paths while preserving the search order.
    _runtime_dirs = list(dict.fromkeys(os.path.abspath(d) for d in _runtime_dirs))
    BASE = next(
        (d for d in _runtime_dirs
         if os.path.isfile(os.path.join(d, "LibreHardwareMonitorLib.dll"))),
        None,
    )
    if BASE is None:
        raise FileNotFoundError(
            "LibreHardwareMonitorLib.dll was not found. Place it and its companion "
            "DLL files in the project's 'dllfiles' folder. Searched: "
            + "; ".join(_runtime_dirs)
        )

    for _d in reversed(_runtime_dirs):
        if os.path.isdir(_d) and _d not in sys.path:
            sys.path.insert(0, _d)

    # Make companion native DLLs in dllfiles discoverable on supported Windows
    # versions. Keep the returned handle alive for the lifetime of the process.
    _dll_directory_handle = None
    if os.name == "nt" and hasattr(os, "add_dll_directory"):
        _dll_directory_handle = os.add_dll_directory(BASE)

    clr.AddReference(os.path.join(BASE, "LibreHardwareMonitorLib.dll"))
    from LibreHardwareMonitor.Hardware import Computer
except Exception:
    log_error(traceback.format_exc())
    raise
