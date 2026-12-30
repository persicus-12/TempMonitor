"""Run TempMonitor and report startup failures even without a console."""
import ctypes
import os
import traceback


def launch():
    from tempmonitor.constants import LOG_FILE, log_error
    try:
        from tempmonitor.app import main
        main()
        return 0
    except Exception as exc:
        log_error(traceback.format_exc())
        if os.name == 'nt':
            message = (
                f"TempMonitor could not start.\n\n{type(exc).__name__}: {exc}\n\n"
                "Check the bundled hardware DLLs and compatible .NET Framework. "
                f"See the diagnostic log:\n{LOG_FILE}"
            )
            try:
                ctypes.windll.user32.MessageBoxW(None, message, 'TempMonitor', 0x10)
            except Exception:
                pass
        return 1


if __name__ == '__main__':
    raise SystemExit(launch())
