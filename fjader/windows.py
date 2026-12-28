"""Start menu integration. Only imported on Windows."""
from .language import tr
import re
import subprocess
import sys
from pathlib import Path

from . import core


APP_ID = "se.fjader.Manager"
MANAGER_ICON = core.ROOT.parent / "se.fjader.Manager.ico"
INSTALLED = ["-B", "-m", "fjader_desktop"]
OLD_PROGRAM = core.ROOT.parent / "Fjader.exe"


def identify_manager():
    import ctypes
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))


def round_corners(hwnd):
    """Ask Windows 11 for its rounded corners. Windows 10 has none and says no."""
    import ctypes
    CORNER_PREFERENCE, ROUND = 33, ctypes.c_int(2)
    return ctypes.windll.dwmapi.DwmSetWindowAttribute(
        ctypes.c_void_p(hwnd), CORNER_PREFERENCE, ctypes.byref(ROUND), ctypes.sizeof(ROUND)) == 0


def mark_manager():
    """GTK leaves its windows with the icon of the program that runs them."""
    import win32api
    import win32con
    import win32gui

    def mark(hwnd, _):
        for kind, size in ((0, 16), (1, 32)):
            handle = win32gui.LoadImage(0, str(MANAGER_ICON), win32con.IMAGE_ICON, size, size,
                                        win32con.LR_LOADFROMFILE)
            win32gui.SendMessage(hwnd, win32con.WM_SETICON, kind, handle)
        return True
    win32gui.EnumThreadWindows(win32api.GetCurrentThreadId(), mark, 0)


def shortcut_identity(path, identity):
    from win32com.propsys import propsys, pscon
    import pythoncom
    try:
        store = propsys.SHGetPropertyStoreFromParsingName(
            # Python from MSYS2 writes paths with forward slashes, which Windows rejects here.
            str(path).replace("/", "\\"), None, 2, propsys.IID_IPropertyStore)  # GPS_READWRITE
        store.SetValue(pscon.PKEY_AppUserModel_ID,
                       propsys.PROPVARIANTType(identity, pythoncom.VT_LPWSTR))
        store.Commit()
    except (pythoncom.com_error, AttributeError, TypeError) as exc:
        # Keep the working icon shortcut even if Explorer locks its properties.
        if sys.stderr:
            print(f"Could not set taskbar identity: {exc}", file=sys.stderr)


def launch_args(args):
    # Python's own program is signed. One made for Fjäder would not be, and Windows Defender has
    # taken such a program for a virus.
    if (core.ROOT.parent / "fjader_desktop.py").is_file():
        return [str(core.ROOT.parent / "pythonw.exe"), *INSTALLED, *args]
    return [str(Path(sys.executable).with_name("pythonw.exe")), str(core.LAUNCHER), *args]


def shortcut(path, args, icon=None):
    from win32com.client import Dispatch
    path.parent.mkdir(parents=True, exist_ok=True)
    link = Dispatch("WScript.Shell").CreateShortcut(str(path))
    exe, *params = launch_args(args)
    link.TargetPath = exe
    link.Arguments = subprocess.list2cmdline(params)
    link.WorkingDirectory = str(core.LAUNCHER.parent)
    if icon:
        link.IconLocation = str(icon) + ",0"
    link.Save()


def app_link(app):

    name = re.sub(r'[<>:"/\\|?*%]', "_", app.name)[:48].strip(" .") or "App"
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name.split(".")[0], re.I):
        name = "_" + name
    number = 1
    while True:
        label = name if number == 1 else f"{name} ({number})"
        path = core.MENU / f"{label}.lnk"
        if label.casefold() != "fjäder" and (not path.exists() or owns(path, app)):
            return path
        number += 1


def owns(path, app):
    from win32com.client import Dispatch
    from pywintypes import com_error
    try:
        link = Dispatch("WScript.Shell").CreateShortcut(str(path))
        if Path(link.TargetPath) == OLD_PROGRAM:
            return link.Arguments == subprocess.list2cmdline(["--run", app.id])
        return any(link.Arguments == subprocess.list2cmdline([*start, "--run", app.id])
                   for start in (INSTALLED, [str(core.LAUNCHER)], [str(core.BASE / "portable" / "fjader-app")]))
    except (com_error, OSError):
        return False


def remove_links(app, keep=None):
    for path in core.MENU.glob("*.lnk"):
        if path != keep and owns(path, app):
            path.unlink()
    if keep is None:
        app.icon.with_suffix(".ico").unlink(missing_ok=True)


def publish(app):
    from PIL import Image, ImageOps
    path = app_link(app)
    ico = app.icon.with_suffix(".ico")
    if app.icon.exists():
        with Image.open(app.icon) as image:
            square = ImageOps.pad(image.convert("RGBA"), (256, 256), method=Image.Resampling.LANCZOS)
            square.save(ico, format="ICO")
    else:
        ico.unlink(missing_ok=True)
    shortcut(path, ["--run", app.id], ico if ico.exists() else MANAGER_ICON)
    shortcut_identity(path, app_id(app))
    remove_links(app, path)


def adopt_cached_icon(app, *, locked=False):
    """Only fill an empty slot after an explicit Fetch request."""
    from contextlib import nullcontext
    import sqlite3
    from .icons import cached_icon
    if not app.auto_icon or app.icon.exists():
        return False
    try:
        data = cached_icon(app.address, app.directory)
        if not data:
            return False
        with nullcontext() if locked else core.locked():
            if core.load(app.id) != app or app.icon.exists():
                return False
            core.write(app.icon, data)
            if not locked:
                publish(app)
        return True
    except sqlite3.Error as exc:
        import logging
        logging.getLogger(__name__).debug("Browser icon cache unavailable: %s", exc)
        return False
    except (OSError, ValueError):
        return False


def current_link(app):
    path = app_link(app)
    if not path.is_file():
        return False
    ico = app.icon.with_suffix(".ico")
    if not app.icon.is_file():
        return not ico.exists()
    return ico.is_file() and path.stat().st_mtime_ns >= ico.stat().st_mtime_ns >= app.icon.stat().st_mtime_ns


def update_pins():
    """Shortcuts that were pinned or copied while Fjäder had a program of its own still ask for it."""
    from win32com.client import Dispatch
    from pywintypes import com_error
    shell = Dispatch("WScript.Shell")
    pins = Path(shell.SpecialFolders("AppData"), "Microsoft/Internet Explorer/Quick Launch/User Pinned/TaskBar")
    for path in [*pins.glob("*.lnk"), *Path(shell.SpecialFolders("Desktop")).glob("*.lnk")]:
        try:
            link = shell.CreateShortcut(str(path))
            if Path(link.TargetPath) != OLD_PROGRAM:
                continue
            exe, *params = launch_args([])
            link.TargetPath = exe
            link.Arguments = f"{subprocess.list2cmdline(params)} {link.Arguments}".strip()
            if link.IconLocation.startswith(",") or "fjader.exe" in link.IconLocation.lower():
                link.IconLocation = f"{MANAGER_ICON},0"
            link.Save()
        except (com_error, OSError) as exc:
            if sys.stderr:
                print(f"Could not update {path.name}: {exc}", file=sys.stderr)


def sync(remove, force=False):
    manager = core.MENU / "Fjäder.lnk"
    if remove:
        manager.unlink(missing_ok=True)
    elif force or not manager.is_file():
        shortcut(manager, [], MANAGER_ICON)
        shortcut_identity(manager, APP_ID)
    if force and not remove:
        update_pins()
    for app in core.apps():
        if remove:
            remove_links(app)
        else:
            if adopt_cached_icon(app, locked=True) or force or not current_link(app):
                publish(app)


def check_lock(directory):
    # Gecko opens parent.lock with exclusive sharing on Windows.
    import msvcrt
    try:
        with (directory / "parent.lock").open("a+b") as lock:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
    except OSError as exc:
        raise ValueError(tr("Close the windows using this profile before continuing.")) from exc
    marker = directory / "fjader.pid"
    if marker.is_file():
        import time
        if time.time() - marker.stat().st_mtime < 5:
            raise ValueError(tr("This profile is starting. Please wait a moment."))


def app_id(app):
    return "se.fjader.WebApp." + app.id


def matches_profile(args, directory):
    return any(flag.lower() in ("-profile", "--profile") and Path(value) == directory
               for flag, value in zip(args, args[1:]))


def attach_taskbar(app, launcher_pid, measure=None):
    # A shortcut launch can outlive the Python entry point. Finish this bounded
    # startup task before exiting, without blocking the Qt event loop.
    from threading import Thread
    Thread(target=_watch_startup, args=(app, launcher_pid, measure), daemon=False).start()


def _watch_startup(app, launcher_pid, measure=None):
    import time
    import pythoncom
    import psutil
    import win32gui
    import win32process
    import pywintypes

    def collect(hwnd, result):
        try:
            if win32gui.IsWindowVisible(hwnd) and win32gui.GetClassName(hwnd) == "MozillaWindowClass":
                pid = win32process.GetWindowThreadProcessId(hwnd)[1]
                process = psutil.Process(pid)
                # Firefox's Windows launcher may have handed off to a child.
                if (pid == launcher_pid or process.ppid() == launcher_pid) and matches_profile(
                        process.cmdline(), app.directory):
                    result.append(hwnd)
        except (psutil.Error, pywintypes.error, OSError):
            pass
        return True

    pythoncom.CoInitialize()
    try:
        icons = {}
        until = time.monotonic() + 18
        pending = app.auto_icon and not app.icon.exists()
        while time.monotonic() < until:
            handles = []
            win32gui.EnumWindows(collect, handles)
            if measure and handles:
                measure(tr("First visible browser window detected"))
                measure = None
            # A closed window may have just released the favicon database.
            if pending and (app.icon.exists() or adopt_cached_icon(app)):
                pending = False
                icons.clear()
            for hwnd in handles:
                try:
                    _apply_window(app, hwnd, icons)
                except (pythoncom.com_error, pywintypes.error, OSError, TypeError, AttributeError) as exc:
                    if sys.stderr:
                        print("Taskbar:", exc, file=sys.stderr)
            if handles and not pending:
                # Reapply after Gecko has initialized its own taskbar settings.
                until = min(until, time.monotonic() + 2.5)
            time.sleep(.8 if handles else (.05 if measure else .25))
    finally:
        pythoncom.CoUninitialize()


def _apply_window(app, hwnd, icons):
    import pythoncom
    import win32con
    import win32gui
    from win32com.propsys import propsys, pscon
    round_corners(hwnd)
    ico = app.icon.with_suffix(".ico")
    if not ico.is_file():
        ico = MANAGER_ICON
    command = subprocess.list2cmdline(launch_args(["--run", app.id]))
    store = propsys.SHGetPropertyStoreForWindow(hwnd, propsys.IID_IPropertyStore)
    for key, value in (
        (pscon.PKEY_AppUserModel_RelaunchCommand, command),
        (pscon.PKEY_AppUserModel_RelaunchDisplayNameResource, app.name),
        (pscon.PKEY_AppUserModel_RelaunchIconResource, str(ico) + ",0"),
        (pscon.PKEY_AppUserModel_ID, app_id(app)),
    ):
        store.SetValue(key, propsys.PROPVARIANTType(value, pythoncom.VT_LPWSTR))

    for kind, size in ((0, 16), (1, 32)):
        if size not in icons:
            icons[size] = win32gui.LoadImage(0, str(ico), win32con.IMAGE_ICON, size, size,
                                             win32con.LR_LOADFROMFILE)
        handle = icons[size]
        win32gui.SendMessageTimeout(hwnd, win32con.WM_SETICON, kind, handle,
                                    win32con.SMTO_ABORTIFHUNG, 300)
