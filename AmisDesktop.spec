# -*- mode: python ; coding: utf-8 -*-

import os
import platform
from pathlib import Path


block_cipher = None

# 环境变量传参（由 scripts/build_desktop.py 设置）
APP_NAME = os.environ.get("APP_NAME", "AmisDesktop")
APP_ENTRY = os.environ.get("APP_ENTRY") or str(Path.cwd() / "main_desktop.py")
ICON_WIN = os.environ.get("ICON_WIN", "assets/icon.ico")
ICON_MAC = os.environ.get("ICON_MAC", "assets/icon.icns")
BUNDLE_ID = os.environ.get("BUNDLE_ID", "")
WIN_VERSION_FILE = os.environ.get("WIN_VERSION_FILE")

OS_NAME = platform.system().lower()

hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
]

a = Analysis(
    [APP_ENTRY],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

if OS_NAME == "darwin":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
        icon=ICON_MAC if ICON_MAC and Path(ICON_MAC).exists() else None,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        name=APP_NAME,
    )
    app = BUNDLE(
        coll,
        name=f"{APP_NAME}.app",
        icon=ICON_MAC if ICON_MAC and Path(ICON_MAC).exists() else None,
        bundle_identifier=BUNDLE_ID if BUNDLE_ID else None,
    )
elif OS_NAME == "windows":
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        icon=ICON_WIN if ICON_WIN and Path(ICON_WIN).exists() else None,
        version=WIN_VERSION_FILE if WIN_VERSION_FILE and Path(WIN_VERSION_FILE).exists() else None,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=False,
        name=APP_NAME,
    )
else:
    # 其他平台，按 onedir 输出
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        name=APP_NAME,
    )


