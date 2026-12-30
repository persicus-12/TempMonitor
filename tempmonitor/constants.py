"""Application paths and platform constants."""
import ctypes
import os
import sys
import traceback
import logging
from logging.handlers import RotatingFileHandler

APP_NAME = "TempMonitor"
VERSION = "1.3.0"
APP_DIR = (os.path.dirname(sys.executable) if getattr(sys, "frozen", False)
           else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(os.environ.get("APPDATA") or APP_DIR, APP_NAME)
try:
    os.makedirs(DATA_DIR, exist_ok=True)
except Exception:
    DATA_DIR = APP_DIR
LOG_FILE = os.path.join(DATA_DIR, "temp_tray_error.log")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
HISTORY_FILE = os.path.join(DATA_DIR, "history.csv")
CPU_THROTTLE_TEMP = 90
HISTORY_KEEP_DAYS = 180
HEALTH_MIN_DAYS = 7
LOG_EVERY_SECONDS = 60
CREATE_NO_WINDOW = 0x08000000

_error_logger = logging.getLogger("tempmonitor.errors")
_error_logger.setLevel(logging.ERROR)
_error_logger.propagate = False


def log_error(text):
    """Append diagnostic errors to a bounded rotating log."""
    try:
        if not _error_logger.handlers:
            os.makedirs(os.path.dirname(LOG_FILE) or ".", exist_ok=True)
            handler = RotatingFileHandler(
                LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
            )
            handler.setFormatter(logging.Formatter(
                "%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S"
            ))
            _error_logger.addHandler(handler)
        _error_logger.error("%s", str(text).rstrip())
    except Exception:
        # Logging must never crash the application.
        pass

def ensure_admin():
    try:
        if ctypes.windll.shell32.IsUserAnAdmin():
            return
    except Exception:
        return
    exe = sys.executable
    if exe.lower().endswith("python.exe"):
        exe = exe[:-10] + "pythonw.exe"
    params = "" if getattr(sys, "frozen", False) else " ".join(f'"{a}"' for a in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 0)
    sys.exit(0)

def single_instance():
    ctypes.windll.kernel32.CreateMutexW(None, False, "TempTrayMonitorMutex")
    if ctypes.windll.kernel32.GetLastError() == 183:
        sys.exit(0)

def initialize_windows():

    # Prevent application startup during PyInstaller analysis
    if not getattr(sys, "frozen", False) and os.environ.get("TEMPMONITOR_BUILD") == "1":
        return

    if os.name == "nt":
        ensure_admin()
        single_instance()

        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass