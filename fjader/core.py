"""XDG storage and desktop entries. No display or running service required."""
from .language import tr
import configparser
from . import browsers
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
LAUNCHER = ROOT.parent / "fjader-app"
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")
WINDOWS = os.name == "nt"
if WINDOWS:
    DATA = Path(os.environ["LOCALAPPDATA"])
BASE = DATA / "fjader"
APPS = BASE / "apps"
PROFILES = BASE / "profiles"
MENU = DATA / "applications"
if WINDOWS:
    MENU = Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Fjäder"


def identifier(value):
    if not re.fullmatch("[0-9a-f]{32}", value):
        raise ValueError(tr("Invalid app ID."))
    return value


def site_address(value):
    value = value.strip()
    if "://" not in value and "." in value.split("/")[0]:
        value = "https://" + value
    return url(value)


def url(value):
    if any(c.isspace() or ord(c) < 32 or c in "\\\x7f" for c in value):
        raise ValueError(tr("The address contains invalid characters."))
    parts = urlsplit(value)
    if (parts.scheme not in ("http", "https") or not parts.hostname
            or parts.username is not None or parts.port == 0):
        raise ValueError(tr("Enter a full HTTP or HTTPS address without a password."))
    return value


def write(path, data):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data if isinstance(data, bytes) else data.encode())
    os.replace(tmp.name, path)


def quote(path):
    value = str(path).replace("%", "%%")
    for c in ('\\', '"', '$', chr(96)):
        value = value.replace(c, '\\' + c)
    return '"' + value.replace('\\', '\\\\') + '"'


@contextmanager
def locked():
    BASE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (BASE / "manager.lock").open("a") as lock:
        if WINDOWS:
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


@dataclass(frozen=True)
class App:
    id: str
    name: str
    address: str
    profile: str
    width: int = 1200
    height: int = 820
    keep: bool = True
    require_ubo: bool = False
    modern_header: bool = True
    browser: str = "librewolf"
    auto_icon: bool = False

    def __post_init__(self):
        if self.browser not in browsers.LABELS:
            raise ValueError(tr("Unknown browser"))
        identifier(self.id)
        identifier(self.profile)
        url(self.address)
        if not self.name.strip() or not self.name.isprintable() or len(self.name) > 90:
            raise ValueError(tr("Enter a name with 1–90 visible characters."))
        if not (360 <= self.width <= 7680 and 320 <= self.height <= 4320):
            raise ValueError(tr("Invalid window size."))

    @property
    def key(self):
        return "fjader-" + self.id

    @property
    def icon(self):
        return APPS / (self.id + ".png")

    @property
    def desktop(self):
        return MENU / (self.key + ".desktop")

    @property
    def directory(self):
        # Preserve the original native LibreWolf layout for 1.0.x installations.
        root = PROFILES if self.browser == "librewolf" else PROFILES / self.browser
        return root / self.profile

    def entry(self, duplicate=False):
        cmd = quote(LAUNCHER)
        name = self.name.replace("\\", "\\\\")
        icon = str(self.icon).replace("\\", "\\\\") if self.icon.exists() else "web-browser"
        return f"""[Desktop Entry]
Type=Application
Name={name}{" (Fjäder)" if duplicate else ""}
GenericName=Fjäder web app
GenericName[sv]=Webbapp i Fjäder
Comment=Open {name} with Fjäder
Comment[sv]=Öppna {name} med Fjäder
Keywords=Fjäder;Fjader;Firefox;LibreWolf;Webbapp;
Icon={icon}
Exec={cmd} --run {self.id}
StartupWMClass={self.key}
Categories=Network;
Terminal=false
Actions=Addons;Browser;Link;

[Desktop Action Addons]
Name=Manage extensions
Name[sv]=Hantera tillägg
Exec={cmd} --addons {self.id}

[Desktop Action Browser]
Name=Open home page in default browser
Name[sv]=Öppna startsidan i standardwebbläsaren
Exec={cmd} --browser {self.id}

[Desktop Action Link]
Name=Open copied link…
Name[sv]=Öppna kopierad länk…
Exec={cmd} --link
"""


def new_id():
    return uuid.uuid4().hex


def load(uid):
    return App(**json.loads((APPS / (identifier(uid) + ".json")).read_text(encoding="utf-8")))


def apps():
    return sorted((load(p.stem) for p in APPS.glob("*.json")), key=lambda a: a.name.casefold())


def other_names():
    """Distinguish local shortcuts with the same visible name, including Mint apps."""
    names = set()
    for path in MENU.glob("*.desktop"):
        if re.fullmatch(r"fjader-[a-f0-9]{32}\.desktop", path.name) or not path.is_file():
            continue
        entry = configparser.ConfigParser(interpolation=None, strict=False)
        try:
            entry.read(path, encoding="utf-8")
            names.add(entry["Desktop Entry"]["Name"].casefold())
        except (OSError, UnicodeError, KeyError, configparser.Error):
            continue
    return names


def refresh_menu(full=False):
    if "KDE" not in os.getenv("XDG_CURRENT_DESKTOP", "").upper().split(":"):
        return
    tool = shutil.which("kbuildsycoca6") or shutil.which("kbuildsycoca5")
    if tool:
        try:
            subprocess.Popen([tool] + (["--noincremental"] if full else []),
                             start_new_session=True)
        except OSError:
            pass  # Plasma can still pick up directory changes itself.


def reindex(entries):
    """Emit separate removal and creation events for directory-watching launchers."""
    # Prepare the complete batch first. Keep stable desktop IDs for pinned apps.
    if not entries:
        return
    MENU.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=MENU, prefix=".fjader-") as tmp:
        staged = Path(tmp)
        for path, content in entries:
            write(staged / (path.name + ".new"), content)
        previous = {}
        try:
            for path, _ in entries:
                if path.is_file():
                    backup = staged / (path.name + ".old")
                    os.replace(path, backup)
                    previous[path] = backup
            if previous:
                time.sleep(0.85)  # let live menu watchers process the first batch
            for path, _ in entries:
                os.replace(staged / (path.name + ".new"), path)
        finally:
            for path, backup in previous.items():
                if not path.exists():
                    os.replace(backup, path)


def sync_entries(force=False, remove=False):
    changed = False
    with locked():
        if WINDOWS:
            from . import windows
            return windows.sync(remove, force=force)
        pending = []
        names = other_names()
        for item in apps():
            if remove:
                item.desktop.unlink(missing_ok=True)
                changed = True
                continue
            content = item.entry(item.name.casefold() in names)
            if force:
                pending.append((item.desktop, content))
            elif not item.desktop.is_file() or item.desktop.read_bytes() != content.encode():
                write(item.desktop, content)
                changed = True
        reindex(pending)
    if changed or force:
        refresh_menu(full=force)


def save(app, image=None):
    with locked():
        for other in apps():
            if other.id != app.id and other.directory == app.directory and other.keep != app.keep:
                raise ValueError(tr("Use the same storage setting as the other apps in this profile."))
        if image:
            write(app.icon, image)
        elif image == b"":
            app.icon.unlink(missing_ok=True)
        if WINDOWS:
            from . import windows
            windows.publish(app)
        else:
            write(app.desktop, app.entry(app.name.casefold() in other_names()))
        write(APPS / (app.id + ".json"), json.dumps(asdict(app), ensure_ascii=False, indent=2))
    refresh_menu()
