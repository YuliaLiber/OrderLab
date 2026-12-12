#!/usr/bin/env python3
"""Reproducible .NET publish profiles on Windows x64 and Intel macOS.
Requires .NET 10 SDK; Native AOT requires native tools on the target OS.
"""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
PROJECT = ROOT / 'src' / 'OrderLab' / 'OrderLab.csproj'
PROFILES = (
    ('Framework-dependent', False, False, False, False),
    ('Self-contained', True, False, False, False),
    ('Single-file', True, True, False, False),
    ('ReadyToRun', True, False, True, False),
    ('Native-AOT', True, False, False, True),
)

def host_rid() -> str:
    bits = platform.machine().lower()
    if bits not in ('x86_64', 'amd64', 'x64'):
        raise RuntimeError('This experiment supports Intel/AMD x64 hosts only.')
    if sys.platform == 'darwin':
        return 'osx-x64'
    if sys.platform == 'win32':
        return 'win-x64'
    raise RuntimeError('For the assigned study, run this script on Windows x64 or Intel macOS.')

def publish(rid: str) -> None:
    # Native AOT compilation cannot target another operating system.
    if rid != host_rid():
        raise RuntimeError(f'Native AOT must be built on the target OS. Host={host_rid()}, target={rid}.')
    subprocess.run(['dotnet', '--version'], check=True)
    for name, self_contained, single, r2r, aot in PROFILES:
        output = ROOT / 'artifacts' / 'publish' / rid / name
        if output.exists():
            import shutil
            shutil.rmtree(output)
        output.mkdir(parents=True)
        cmd = ['dotnet', 'publish', str(PROJECT), '-c', 'Release', '-r', rid,
               '--self-contained', str(self_contained).lower(), '-o', str(output),
               f'-p:PublishSingleFile={str(single).lower()}',
               f'-p:PublishReadyToRun={str(r2r).lower()}',
               f'-p:PublishAot={str(aot).lower()}',
               '-p:DebugType=None', '-p:DebugSymbols=false']
        if single:
            cmd += ['-p:IncludeNativeLibrariesForSelfExtract=true']
        if not aot:
            cmd += ['-p:PublishTrimmed=false']
        print(f'\nPublishing {name} for {rid}', flush=True)
        subprocess.run(cmd, check=True, cwd=ROOT)
        app = output / ('OrderLab.exe' if rid == 'win-x64' else 'OrderLab')
        if not app.is_file():
            raise FileNotFoundError(f'Missing published app: {app}')
        if rid == 'osx-x64':
            app.chmod(app.stat().st_mode | 0o111)
        result = subprocess.run([str(app), 'selftest'], check=True,
                                capture_output=True, text=True)
        if 'selftest=passed' not in result.stdout:
            raise RuntimeError(f'Selftest failed for {name}: {result.stdout}')
        print(f'{name}: selftest=passed', flush=True)
    print('Five profiles published and self-tested on this OS.', flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rid', choices=('win-x64', 'osx-x64'),
                        help='Target runtime identifier (must match local OS).')
    args = parser.parse_args()
    try:
        publish(args.rid or host_rid())
    except (subprocess.CalledProcessError, OSError, RuntimeError) as exc:
        sys.exit(f'Publishing failed: {exc}')
