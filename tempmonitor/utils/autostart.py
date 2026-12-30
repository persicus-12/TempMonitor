"""Windows logon task integration."""
import os, subprocess, sys
from ..constants import APP_NAME, APP_DIR, CREATE_NO_WINDOW
def set_autostart(enable):
    try:
        if enable:
            if getattr(sys, "frozen", False):
                exe, arg = sys.executable, ""
            else:
                exe = sys.executable
                if exe.lower().endswith("python.exe"):
                    exe = exe[:-10] + "pythonw.exe"
                launcher = os.path.join(APP_DIR, "TempMonitor.pyw")
                if not os.path.exists(launcher):
                    launcher = os.path.join(APP_DIR, "main.py")
                arg = f'"{launcher}"'
            q = lambda s: s.replace("'", "''")
            ps = (
                f"$a = New-ScheduledTaskAction -Execute '{q(exe)}'"
                + (f" -Argument '{q(arg)}'" if arg else "") + "; "
                "$t = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME; "
                "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries "
                "-DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero); "
                "$p = New-ScheduledTaskPrincipal -UserId $env:USERNAME "
                "-LogonType Interactive -RunLevel Highest; "
                f"Register-ScheduledTask -TaskName '{APP_NAME}' -Action $a -Trigger $t "
                "-Settings $s -Principal $p -Force"
            )
        else:
            ps = (f"Unregister-ScheduledTask -TaskName '{APP_NAME}' "
                  "-Confirm:$false -ErrorAction SilentlyContinue")
        r = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
            creationflags=CREATE_NO_WINDOW, capture_output=True, timeout=30)
        return r.returncode == 0
    except Exception:
        return False
