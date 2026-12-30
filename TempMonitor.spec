# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH)
dll_root = root / 'dllfiles'
if not (dll_root / 'LibreHardwareMonitorLib.dll').is_file():
    raise SystemExit('Place LibreHardwareMonitorLib.dll and companions in dllfiles first.')

# Preserve companion configuration files, native subdirectories and notices.
datas = [(str(p), str(Path('dllfiles') / p.relative_to(dll_root).parent))
         for p in sorted(dll_root.rglob('*'))
         if p.is_file() and p.name != '.gitkeep']
binaries = []
hiddenimports = ['clr', 'pystray._win32', 'PIL.ImageTk', '_cffi_backend',
                 'tkinter', 'tkinter.ttk', 'tkinter.font', 'tkinter.messagebox',
                 'tkinter.filedialog', 'tkinter.simpledialog']
for package in ('pythonnet', 'clr_loader', 'arabic_reshaper', 'bidi', 'psutil'):
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis([str(root / 'main.py')], pathex=[str(root)], binaries=binaries,
             datas=datas, hiddenimports=hiddenimports, hookspath=[],
             hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='TempMonitor',
          debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
          console=False, disable_windowed_traceback=False, uac_admin=True,
          icon=str(root / 'assets' / 'TempMonitor.ico'),
          version=str(root / 'assets' / 'windows_version.txt'))
# Avoid elevated one-file extraction into a temporary directory.
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False,
               upx_exclude=[], name='TempMonitor')
