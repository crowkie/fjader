"""Start menu integration. Only imported on Windows."""
import re
import subprocess
import sys
from pathlib import Path

from . import core


def shortcut(path, args, icon=None):
    from win32com.client import Dispatch
    path.parent.mkdir(parents=True, exist_ok=True)
    link = Dispatch("WScript.Shell").CreateShortcut(str(path))
    link.TargetPath = str(Path(sys.executable).with_name("pythonw.exe"))
    link.Arguments = subprocess.list2cmdline([str(core.LAUNCHER), *args])
    link.WorkingDirectory = str(core.LAUNCHER.parent)
    if icon:
        link.IconLocation = str(icon) + ",0"
    link.Save()


def app_link(app):
    # The UUID suffix identifies owned links even after a rename.
    name = re.sub(r'[<>:"/\\|?*%]', "_", app.name)[:48].strip(" .") or "App"
    return core.MENU / f"{name} [{app.id[:12]}].lnk"


def remove_links(app, keep=None):
    for path in core.MENU.glob("*.lnk"):
        if path.stem.endswith(f" [{app.id[:12]}]") and path != keep:
            path.unlink()
    if keep is None:
        app.icon.with_suffix(".ico").unlink(missing_ok=True)


def publish(app):
    from PIL import Image
    path = app_link(app)
    ico = app.icon.with_suffix(".ico")
    if app.icon.exists():
        with Image.open(app.icon) as image:
            image.convert("RGBA").resize((256, 256)).save(ico, format="ICO")
    else:
        ico.unlink(missing_ok=True)
    shortcut(path, ["--run", app.id], ico if ico.exists() else Path(sys.executable))
    remove_links(app, path)


def sync(remove):
    manager = core.MENU / "Fjäder.lnk"
    if remove:
        manager.unlink(missing_ok=True)
    else:
        shortcut(manager, [])
    for app in core.apps():
        if remove:
            remove_links(app)
        else:
            publish(app)


def check_lock(directory):
    # Gecko opens parent.lock with exclusive sharing on Windows.
    import msvcrt
    try:
        with (directory / "parent.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError as exc:
        raise ValueError("Close the windows using this profile before continuing.") from exc
    marker = directory / "fjader.pid"
    if marker.is_file():
        import time
        if time.time() - marker.stat().st_mtime < 5:
            raise ValueError("This profile is starting. Please wait a moment.")
