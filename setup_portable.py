"""Install an isolated, user-owned copy from the extracted source tree."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import venv

from fjader import core

SOURCE = Path(__file__).resolve().parent
DEST = core.BASE / "portable"
ENV = DEST / "venv"
PYTHON = ENV / ("Scripts/python.exe" if core.WINDOWS else "bin/python")
MARK = DEST / "portable-mode"
MANAGER = core.MENU / "se.fjader.Manager.desktop"
ICON = core.DATA / "icons/hicolor/scalable/apps/se.fjader.Manager.svg"


def run(*args):
    subprocess.run([str(x) for x in args], check=True)


def install(uv=False):
    if DEST.exists() and not MARK.is_file():
        raise SystemExit(f"Refusing to overwrite an unmanaged directory: {DEST}")
    DEST.mkdir(mode=0o700, parents=True, exist_ok=True)
    MARK.touch()
    requirements = SOURCE / "requirements-portable.txt"
    if uv:
        executable = os.environ.get("FJADER_UV", "uv") if core.WINDOWS else "uv"
        if not PYTHON.is_file():
            run(executable, "venv", "--python", "3.13", ENV)
        run(executable, "pip", "install", "--python", PYTHON, "--require-hashes", "--only-binary=:all:", "-r", requirements)
    else:
        if not PYTHON.is_file():
            venv.EnvBuilder(with_pip=True).create(ENV)
        run(PYTHON, "-m", "pip", "install", "--require-hashes", "--only-binary=:all:", "-r", requirements)
    if core.WINDOWS:
        if not PYTHON.with_name("pythonw.exe").is_file():
            raise SystemExit("Missing pythonw.exe. Install 64-bit Python 3.13 and retry.")
        run(PYTHON, "-c", "from PySide6 import QtWidgets, QtSvg; import PIL, psutil, win32gui, win32com.client")
    files = [SOURCE / "fjader-app", SOURCE / "se.fjader.Manager.svg", SOURCE / "LICENSE",
             SOURCE / "fjader/window.css", *SOURCE.glob("fjader/*.py")]
    if core.WINDOWS:
        files.append(SOURCE / "se.fjader.Manager.ico")
    for path in files:
        target = DEST / path.relative_to(SOURCE)
        target.parent.mkdir(exist_ok=True)
        shutil.copy2(path, target)
    # Only prune Python modules in the managed package after copying succeeds.
    for module in (DEST / "fjader").glob("*.py"):
        if not (SOURCE / "fjader" / module.name).exists():
            module.unlink()
    if not core.WINDOWS:
        # The desktop entry and all app shortcuts use the same venv launcher.
        wrapper = DEST / "fjader-app"
        wrapper.replace(DEST / "manager.py")
        core.write(wrapper, '''#!/bin/sh
root=$(dirname "$0")
exec "$root/venv/bin/python" "$root/manager.py" "$@"
''')
        wrapper.chmod(0o700)
        core.write(ICON, (SOURCE / "se.fjader.Manager.svg").read_bytes())
        text = (SOURCE / "se.fjader.Manager.desktop").read_text(encoding="utf-8")
        text = text.replace("/usr/lib/fjader/fjader-app", core.quote(wrapper))
        text = text.replace("Network;GTK;", "Network;Qt;")
        core.write(MANAGER, text)
    script = DEST / ("fjader-app" if core.WINDOWS else "manager.py")
    run(PYTHON, script, "--sync")
    print("Installed. Open Fjäder from the application menu.")


def uninstall():
    if not MARK.is_file() or DEST.is_symlink():
        raise SystemExit("No portable installation found.")
    script = DEST / ("fjader-app" if core.WINDOWS else "manager.py")
    if PYTHON.is_file() and script.is_file():
        run(PYTHON, script, "--remove-shortcuts")
    if not core.WINDOWS and MANAGER.exists() and str(DEST) in MANAGER.read_text(encoding="utf-8"):
        MANAGER.unlink()
        ICON.unlink(missing_ok=True)
    shutil.rmtree(DEST)
    print("Removed the portable program. Profiles and app settings were kept.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--remove", action="store_true")
    parser.add_argument("--uv", action="store_true", help="Use uv to manage the Python runtime")
    args = parser.parse_args()
    if args.remove:
        uninstall()
    else:
        install(args.uv)
