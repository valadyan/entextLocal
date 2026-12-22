# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=(collect_dynamic_libs("PySide6")),
    datas=(
        [('resources\dicts', 'resources\dicts'), ('app/ui/qml', 'app/ui/qml')]
        + collect_data_files('lemminflect')
        + collect_data_files('simplemma')
        + collect_data_files("PySide6")
    ),
    hiddenimports=['numpy.core.multiarray', 'pyttsx3.drivers', 'pyttsx3.drivers.sapi5'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
a.datas.append(("VERSION", SPECPATH + "/VERSION", "DATA"))
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='main',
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
)
