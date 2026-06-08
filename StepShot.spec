# -*- mode: python ; coding: utf-8 -*-

from pathlib import Path

project_root = Path.cwd()
conda_root = Path(r"C:\Users\delou\anaconda3")
binaries = []

for dll_name in (
    "ffi-8.dll",
    "ffi.dll",
    "libffi-8.dll",
    "libffi.dll",
    "libcrypto-3-x64.dll",
    "libssl-3-x64.dll",
    "liblzma.dll",
    "libbz2.dll",
    "libexpat.dll",
    "tcl86t.dll",
    "tk86t.dll",
):
    dll_path = conda_root / "Library" / "bin" / dll_name
    if dll_path.exists():
        binaries.append((str(dll_path), "."))

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=[('config', 'config'), ('assets', 'assets')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    name='StepShot',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project_root / 'assets' / 'app_icon.ico'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='StepShot',
)
