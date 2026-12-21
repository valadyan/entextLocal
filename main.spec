# -*- mode: python ; coding: utf-8 -*-

import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs


project_root = Path(SPECPATH)

a = Analysis(
    [str(project_root / "main.py")],
    pathex=[str(project_root)],
    binaries=collect_dynamic_libs("PySide6"),
    datas=(
        [
            (str(project_root / "resources" / "dicts"), "resources/dicts"),
            (str(project_root / "app" / "ui" / "qml"), "app/ui/qml"),
        ]
        + collect_data_files("lemminflect")
        + collect_data_files("simplemma")
        + collect_data_files("PySide6")
    ),
    hiddenimports=["numpy.core.multiarray", "pyttsx3.drivers", "pyttsx3.drivers.sapi5"],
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
    exclude_binaries=True,
    name="EnText",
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

bundle = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="EnText",
)

if sys.platform == "darwin":
    app = BUNDLE(
        bundle,
        name="EnText.app",
        bundle_identifier="org.entext.app",
        info_plist={
            "NSHighResolutionCapable": "True",
            "LSMinimumSystemVersion": "12.0",
            "CFBundleShortVersionString": os.environ.get("ENTEXT_VERSION", "0.1.0"),
        },
    )
