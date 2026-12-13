"""Browser selection is explicit. Never fall back to another profile or engine."""
from .language import tr
import os
from pathlib import Path
import shutil
import subprocess

FLATPAKS = {"firefox-flatpak": "org.mozilla.firefox", "librewolf-flatpak": "io.gitlab.librewolf-community"}
LABELS = {"librewolf": "LibreWolf", "firefox": "Firefox",
          "librewolf-flatpak": "LibreWolf (Flatpak)", "firefox-flatpak": "Firefox (Flatpak)"}
UBO = "https://addons.mozilla.org/firefox/addon/ublock-origin/"


def options():
    return ["librewolf", "firefox"] if os.name == "nt" else list(LABELS)


def native(browser):
    if os.name != "nt":
        return shutil.which(browser)
    import winreg
    exe = browser + ".exe"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            key = r"Software\Microsoft\Windows\CurrentVersion\App Paths" + "\\" + exe
            with winreg.OpenKey(hive, key) as handle:
                candidate = Path(winreg.QueryValueEx(handle, "")[0].strip('"'))
                if candidate.is_absolute() and candidate.is_file():
                    return str(candidate)
        except OSError:
            pass
    folder = "Mozilla Firefox" if browser == "firefox" else "LibreWolf"
    for base in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if base in os.environ:
            for parent in (Path(os.environ[base]), Path(os.environ[base])/"Programs"):
                candidate = parent / folder / exe
                if candidate.is_file():
                    return str(candidate)
    return None


def installed(browser):
    if browser not in options():
        return False
    if browser not in FLATPAKS:
        return bool(native(browser))
    if not shutil.which("flatpak"):
        return False
    try:
        return subprocess.run(["flatpak", "info", FLATPAKS[browser]], timeout=4,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def default():
    return next((b for b in options() if installed(b)), "firefox")


def prefix(app):
    browser = app.browser
    if browser not in options():
        raise ValueError(f"{browser} is unavailable on this system.")
    if browser in FLATPAKS:
        return ["flatpak", "run", "--filesystem=" + str(app.directory),
                "--env=MOZ_APP_REMOTINGNAME=" + app.key, "--env=MOZ_DBUS_APP_NAME=" + app.key,
                FLATPAKS[browser]]
    if os.name == "nt":
        path = native(browser)
        if not path:
            raise FileNotFoundError(tr("Install {browser} or choose another browser.").format(browser=LABELS[browser]))
        return [path]
    return [browser]
