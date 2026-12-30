"""Build and validate TempMonitor's Windows x64 release on a Windows machine."""
from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import struct
import subprocess
import sys
import venv
import zipfile

ROOT = Path(__file__).resolve().parent
VERSION = re.search(r'^VERSION = "([^"]+)"', (ROOT / 'tempmonitor/constants.py').read_text(), re.M)[1]
NAME = f'TempMonitor-{VERSION}-windows-x64-portable.zip'
MAIN_DLL = 'LibreHardwareMonitorLib.dll'


def dll_inventory(folder: Path) -> list[Path]:
    main = folder / MAIN_DLL
    if not main.is_file() or main.stat().st_size == 0:
        raise ValueError(f'Copy {MAIN_DLL} and all its companion files to {folder}.')
    result = sorted(p.relative_to(folder) for p in folder.rglob('*')
                    if p.is_file() and p.name != '.gitkeep')
    if any((folder / p).stat().st_size == 0 and p.suffix.lower() == '.dll' for p in result):
        raise ValueError('The DLL folder contains an empty DLL file.')
    return result


def verify_x64_pe(path: Path) -> None:
    with path.open('rb') as f:
        if f.read(2) != b'MZ':
            raise ValueError(f'{path.name} is not a Windows PE executable.')
        f.seek(0x3c)
        offset = f.read(4)
        if len(offset) != 4:
            raise ValueError(f'{path.name} has an incomplete DOS header.')
        f.seek(struct.unpack('<I', offset)[0])
        if f.read(6) != b'PE\x00\x00\x64\x86':
            raise ValueError(f'{path.name} is not an x64 PE executable.')


def digest(path: Path) -> str:
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify_bundle(bundle: Path, source: Path, inventory: list[Path]) -> None:
    verify_x64_pe(bundle / 'TempMonitor.exe')
    for relative in inventory:
        packaged = bundle / '_internal' / 'dllfiles' / relative
        if not packaged.is_file() or digest(packaged) != digest(source / relative):
            raise ValueError(f'Missing or changed DLL companion in package: {relative}')
    if not (bundle / '_internal' / 'python312.dll').is_file():
        raise ValueError('The embedded Python runtime is missing.')


def portable_zip(bundle: Path, destination: Path) -> None:
    temp = destination.with_suffix('.tmp')
    try:
        with zipfile.ZipFile(temp, 'w', compression=zipfile.ZIP_DEFLATED) as z:
            for path in sorted(bundle.rglob('*')):
                if path.is_file():
                    z.write(path, Path(bundle.name) / path.relative_to(bundle))
        with zipfile.ZipFile(temp) as z:
            bad = z.testzip()
            if bad:
                raise ValueError(f'ZIP verification failed: {bad}')
        temp.replace(destination)
    finally:
        temp.unlink(missing_ok=True)


def find_iscc() -> Path:
    candidates = [shutil.which('ISCC.exe')]
    for key in ('ProgramFiles(x86)', 'ProgramFiles', 'LOCALAPPDATA'):
        if (base := os.environ.get(key)):
            candidates.extend((Path(base) / 'Inno Setup 6' / 'ISCC.exe',
                               Path(base) / 'Programs' / 'Inno Setup 6' / 'ISCC.exe'))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)
    raise ValueError('Inno Setup 6 was not found. Install it or add ISCC.exe to PATH.')


def run(*command: str | Path, env=None) -> None:
    print('>', subprocess.list2cmdline([str(x) for x in command]), flush=True)
    subprocess.run([str(x) for x in command], cwd=ROOT, env=env, check=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installer', action='store_true', help='also compile Inno Setup installer')
    args = parser.parse_args(argv)
    try:
        if sys.platform != 'win32' or platform.machine().lower() not in ('amd64', 'x86_64') or struct.calcsize('P') != 8:
            raise ValueError('Build on Windows with x64 Python; this is not a cross-compiler.')
        if sys.version_info[:2] != (3, 12):
            raise ValueError('Python 3.12 x64 is required on the build PC.')
        inventory = dll_inventory(ROOT / 'dllfiles')
        compiler = find_iscc() if args.installer else None
        release = ROOT / 'release'
        release.mkdir(exist_ok=True)
        output = release / NAME
        installer = release / f'TempMonitor-Setup-{VERSION}-x64.exe'
        # Do not mistake a stale release for a successful new build.
        for old in (output, installer, release / 'SHA256SUMS.txt'):
            old.unlink(missing_ok=True)
        env_dir = ROOT / '.build-env'
        python = env_dir / 'Scripts' / 'python.exe'
        if not python.is_file():
            print('[1/5] Creating isolated build environment', flush=True)
            venv.EnvBuilder(with_pip=True).create(env_dir)
        else:
            print('[1/5] Reusing isolated build environment', flush=True)
        env = os.environ.copy()
        env.pop('TEMPMONITOR_BUILD', None)
        run(python, '-c', 'import sys, struct; assert sys.version_info[:2] == (3, 12) and struct.calcsize("P") == 8', env=env)
        print('[2/5] Installing build dependencies', flush=True)
        run(python, '-m', 'pip', 'install', '-r', 'requirements-build.txt', env=env)
        print('[3/5] Running unit tests', flush=True)
        run(python, '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_*.py', env=env)
        print('[4/5] Compiling Windows application', flush=True)
        env['TEMPMONITOR_BUILD'] = '1'
        run(python, '-m', 'PyInstaller', '--noconfirm', '--clean',
            '--distpath', ROOT / 'dist', '--workpath', ROOT / 'build',
            'TempMonitor.spec', env=env)
        print('[5/5] Verifying executable and bundling release', flush=True)
        bundle = ROOT / 'dist' / 'TempMonitor'
        verify_bundle(bundle, ROOT / 'dllfiles', inventory)
        shutil.copy2(ROOT / 'PORTABLE_README.txt', bundle / 'README.txt')
        portable_zip(bundle, output)
        products = [output]
        if compiler:
            run(compiler, f'/DAppVersion={VERSION}', 'TempMonitor.iss')
            # Installer bootstrapper can be 32-bit even for an x64 payload.
            if not installer.is_file() or installer.stat().st_size == 0:
                raise ValueError('The installer output was not generated.')
            products.append(installer)
        (release / 'SHA256SUMS.txt').write_text(
            ''.join(f'{digest(p)}  {p.name}\n' for p in products), encoding='utf-8')
        print('\nBUILD SUCCESSFUL. Share these files from release:', flush=True)
        for product in products:
            print(product)
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'\nBUILD FAILED: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
