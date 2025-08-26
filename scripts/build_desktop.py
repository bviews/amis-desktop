"""
跨平台 PyInstaller 打包脚本

功能
- macOS/Windows 一键打包 `main_desktop.py`
- Windows 误报缓解：禁用 UPX、写入版本资源、可选签名
- 生成 dist/file_info.txt，记录产物 SHA256 哈希

用法示例
  macOS:
    python scripts/build_desktop.py --name AmisDesktop --onedir \
      --bundle-id com.tany.amisdesktop --icon-mac assets/icon.icns

  Windows:
    py -3 scripts/build_desktop.py --name AmisDesktop --onedir \
      --icon-win assets/icon.ico --company "Tan-Y" --product "Amis Desktop"

可选签名
  Windows: 若设置环境变量 SIGNTOOL (signtool.exe 路径，可选)，WIN_CERT_PFX，WIN_CERT_PWD，WIN_TIMESTAMP_URL
           将自动对 exe 进行签名
  macOS:   若设置环境变量 MAC_CODESIGN_ID，将对 .app 进行签名
"""

from __future__ import annotations

import argparse
import hashlib
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENTRY = REPO_ROOT / "main_desktop.py"
DIST_DIR = REPO_ROOT / "dist"
BUILD_DIR = REPO_ROOT / "build"


def run(cmd: List[str]) -> None:
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True)


def ensure_dirs() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)


def write_windows_version_file(args: argparse.Namespace) -> Path:
    """生成 PyInstaller 使用的 Windows 版本资源文件并返回其路径。"""
    version = args.version
    company = args.company or "Tan-Y"
    product = args.product or args.name
    copyright_text = args.copyright or "(C) 2025 Tan-Y"
    original_filename = f"{args.name}.exe"
    content = f"""
VSVersionInfo(
  ffi=FixedFileInfo(filevers=({version.replace('.', ',')}, 0), prodvers=({version.replace('.', ',')}, 0),
                    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', '{company}'),
        StringStruct('FileDescription', '{product}'),
        StringStruct('FileVersion', '{version}'),
        StringStruct('InternalName', '{args.name}'),
        StringStruct('LegalCopyright', '{copyright_text}'),
        StringStruct('OriginalFilename', '{original_filename}'),
        StringStruct('ProductName', '{product}'),
        StringStruct('ProductVersion', '{version}')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
""".strip()
    vf_path = BUILD_DIR / "win_version_info.txt"
    vf_path.write_text(content, encoding="utf-8")
    return vf_path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_file_info(target: Path, os_name: str, extra_lines: List[str] | None = None) -> None:
    sha256 = sha256_file(target)
    info_path = DIST_DIR / "file_info.txt"
    info_lines = [
        f"os={os_name}",
        f"path={target.as_posix()}",
        f"sha256={sha256}",
    ]
    if extra_lines:
        info_lines.extend(extra_lines)
    info_path.write_text("\n".join(info_lines) + "\n", encoding="utf-8")
    print(f"[info] 写入 {info_path}")


def maybe_codesign_macos(app_path: Path) -> None:
    sign_id = os.environ.get("MAC_CODESIGN_ID")
    if not sign_id:
        print("[macOS] 未设置 MAC_CODESIGN_ID，跳过签名。")
        return
    cmd = [
        "codesign",
        "--deep",
        "--force",
        "--options",
        "runtime",
        "--sign",
        sign_id,
        str(app_path),
    ]
    try:
        run(cmd)
        print("[macOS] 代码签名完成。")
    except Exception as e:
        print(f"[macOS] 代码签名失败: {e}")


def maybe_codesign_windows(exe_path: Path) -> None:
    signtool = os.environ.get("SIGNTOOL", "signtool")
    cert = os.environ.get("WIN_CERT_PFX")
    pwd = os.environ.get("WIN_CERT_PWD")
    ts = os.environ.get("WIN_TIMESTAMP_URL", "http://timestamp.sectigo.com")
    if not cert or not Path(cert).exists():
        print("[Windows] 未设置 WIN_CERT_PFX 或文件不存在，跳过签名。")
        return
    cmd = [
        signtool,
        "sign",
        "/fd",
        "sha256",
        "/f",
        cert,
        "/p",
        pwd or "",
        "/tr",
        ts,
        "/td",
        "sha256",
        str(exe_path),
    ]
    try:
        run(cmd)
        print("[Windows] 代码签名完成。")
    except Exception as e:
        print(f"[Windows] 代码签名失败: {e}")


def build(args: argparse.Namespace) -> None:
    ensure_dirs()

    os_name = platform.system().lower()
    entry = Path(args.entry).resolve()
    if not entry.exists():
        raise FileNotFoundError(f"入口文件不存在: {entry}")

    pyinstaller = [sys.executable, "-m", "PyInstaller"]

    # 使用 .spec 构建，环境变量注入参数
    spec_path = REPO_ROOT / "AmisDesktop.spec"
    env = os.environ.copy()
    env["APP_NAME"] = args.name
    env["APP_ENTRY"] = str(entry)
    env["ICON_WIN"] = args.icon_win
    env["ICON_MAC"] = args.icon_mac
    env["BUNDLE_ID"] = args.bundle_id or ""

    # Windows 版本资源给到环境变量由 .spec 读取
    if os_name == "windows":
        version_file = write_windows_version_file(args)
        env["WIN_VERSION_FILE"] = str(version_file)

    # onedir/onefile 选择：.spec 默认 onedir，如要 onefile，则直接追加 --onefile
    pi_args: List[str] = [
        "--noconfirm",
        "--clean",
        "--workpath",
        str(BUILD_DIR),
        "--distpath",
        str(DIST_DIR),
        str(spec_path),
    ]
    if args.onefile:
        pi_args.insert(0, "--onefile")

    # 执行 PyInstaller + .spec
    print(f"[build] 使用 spec: {spec_path}")
    subprocess.run(pyinstaller + pi_args, check=True, env=env)

    # 产物路径与签名/哈希
    if os_name == "darwin":
        app_path = DIST_DIR / f"{args.name}.app"
        if app_path.exists():
            maybe_codesign_macos(app_path)
            bin_dir = app_path / "Contents" / "MacOS"
            bin_path = bin_dir / args.name
            if not bin_path.exists() and bin_dir.exists():
                # 回退到任意可执行文件
                for p in bin_dir.iterdir():
                    if p.is_file() and os.access(p, os.X_OK):
                        bin_path = p
                        break
            if not bin_path.exists():
                raise RuntimeError("未找到 .app 内的可执行文件")
            write_file_info(bin_path, os_name, extra_lines=[f"bundle={app_path.as_posix()}"])
            # 构建成功后清理 build 目录
            if not args.keep_build and BUILD_DIR.exists():
                shutil.rmtree(BUILD_DIR, ignore_errors=True)
                print("[clean] 已删除 build 目录")
            print(f"[ok] 打包完成: {app_path}")
        else:
            raise RuntimeError("未找到 .app 产物")
    elif os_name == "windows":
        exe_path = (DIST_DIR / args.name / f"{args.name}.exe") if not args.onefile else (DIST_DIR / f"{args.name}.exe")
        if exe_path.exists():
            maybe_codesign_windows(exe_path)
            write_file_info(exe_path, os_name)
            if not args.keep_build and BUILD_DIR.exists():
                shutil.rmtree(BUILD_DIR, ignore_errors=True)
                print("[clean] 已删除 build 目录")
            print(f"[ok] 打包完成: {exe_path}")
        else:
            raise RuntimeError("未找到 .exe 产物")
    else:
        print("[warn] 非 macOS/Windows 平台，已跳过后续签名/哈希步骤。")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="PyInstaller 跨平台打包")
    p.add_argument("--name", default="AmisDesktop", help="应用名称")
    p.add_argument("--entry", default=str(DEFAULT_ENTRY), help="入口脚本路径")
    p.add_argument("--onedir", action="store_true", default=True, help="按目录输出(默认)")
    p.add_argument("--onefile", action="store_true", help="单文件输出")
    p.add_argument("--icon-mac", default="assets/icon.icns", help="macOS 图标(.icns)")
    p.add_argument("--icon-win", default="assets/icon.ico", help="Windows 图标(.ico)")
    p.add_argument("--bundle-id", default="", help="macOS Bundle Identifier")
    p.add_argument("--version", default="0.1.0", help="版本号")
    p.add_argument("--company", default="", help="Windows CompanyName")
    p.add_argument("--product", default="", help="Windows ProductName")
    p.add_argument("--copyright", default="", help="Windows Copyright")
    p.add_argument("--keep-build", action="store_true", help="保留 build 目录")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    try:
        build(args)
    except subprocess.CalledProcessError as e:
        print(f"[err] PyInstaller 命令失败: {e}")
        sys.exit(e.returncode if hasattr(e, "returncode") else 1)
    except Exception as e:
        print(f"[err] 打包失败: {e}")
        sys.exit(1)
