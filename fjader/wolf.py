"""Firefox and LibreWolf profile preparation and startup."""
import base64
import json
import os
import shutil
import subprocess
from pathlib import Path
from . import core, browsers


def available(directory):
    if not directory.exists():
        return
    if core.WINDOWS:
        from .windows import check_lock
        return check_lock(directory)
    import fcntl
    # LibreWolf needs a short time to acquire .parentlock after Popen.
    marker = directory / "fjader.pid"
    if marker.is_file():
        try:
            pid = int(marker.read_text(encoding="utf-8"))
            args = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        except (OSError, ValueError):
            args = []
        if os.fsencode(directory) in args:
            raise ValueError("Profilen startar eller används redan. Stäng dess fönster först.")
    with (directory / ".parentlock").open("a") as lock:
        try:
            fcntl.lockf(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Profilen används. Stäng dess webbläsarfönster och försök igen.") from None


def remove(app, purge):
    with core.locked():
        if core.load(app.id) != app:
            raise ValueError("Appen har ändrats. Öppna den igen.")
        if purge:
            if any(a.directory == app.directory and a.id != app.id for a in core.apps()):
                raise ValueError("Profilen används av andra appar.")
            available(app.directory)
            if app.directory.exists():
                shutil.rmtree(app.directory)
        if core.WINDOWS:
            from .windows import remove_links
            remove_links(app)
        else:
            app.desktop.unlink(missing_ok=True)
        app.icon.unlink(missing_ok=True)
        (core.APPS / (app.id + ".json")).unlink()
    core.refresh_menu()


def ublock(app):
    try:
        data = json.loads((app.directory / "extensions.json").read_text(encoding="utf-8"))
        for addon in data["addons"]:
            if addon["id"] == "uBlock0@raymondhill.net":
                return "Aktivt" if addon.get("active") else "Inaktiverat"
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return "Ej bekräftat"


# LibreWolf 162 browser.xhtml command IDs. These apply only to managed profiles.
WINDOW_SHORTCUTS = (
    "key_newNavigatorTab",                         # Ctrl+T
    "key_newNavigatorTabContainer",                # Ctrl+Alt+T
    "key_restoreLastClosedTabOrWindowOrSession",   # Ctrl+Shift+T
    "key_newNavigator",                            # Ctrl+N
    "key_undoCloseWindow",                         # Ctrl+Shift+N
    "key_privatebrowsing",                         # Ctrl+Shift+P
)


def configure_shortcuts(directory):
    # Gecko CustomKeys uses an empty object to clear a built-in shortcut.
    path = directory / "customKeys.json"
    try:
        keys = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        keys = {}
    if not isinstance(keys, dict):
        raise ValueError("Profilens customKeys.json är ogiltig. Filen har lämnats orörd.")
    if any(keys.get(key) != {} for key in WINDOW_SHORTCUTS):
        keys.update({key: {} for key in WINDOW_SHORTCUTS})
        core.write(path, json.dumps(keys, ensure_ascii=False, indent=2))


def window_styles(app):
    # App names cannot contain control characters. JSON quoting escapes both
    # quotes and backslashes, keeping the whole name inside one CSS string.
    name = json.dumps(app.name, ensure_ascii=False)
    icon = "linear-gradient(135deg, AccentColor, color-mix(in srgb, AccentColor 60%, Canvas))"
    tile, size = "transparent", "contain"
    if app.icon.is_file():
        from PIL import Image
        # RGBA resizing uses premultiplied alpha, so invisible pixels don't
        # change the average colour of transparent monochrome logos.
        try:
            with Image.open(app.icon) as image:
                r, g, b, alpha = image.convert("RGBA").resize((1, 1)).getpixel((0, 0))
            if alpha < 200:
                tile = "#334155" if 0.2126*r + 0.7152*g + 0.0722*b > 145 else "#eff3fa"
                size = "76%"
            png = base64.b64encode(app.icon.read_bytes()).decode("ascii")
            icon = f'url("data:image/png;base64,{png}")'
        except (OSError, ValueError, Image.DecompressionBombError):
            pass  # A damaged icon should not prevent the app from opening.
    variables = (f":root {{ --fjader-name: {name}; --fjader-icon: {icon}; "
                 f"--fjader-tile: {tile}; --fjader-size: {size}; }}\n")
    return variables + (core.ROOT / "window.css").read_text(encoding="utf-8")


def prepare(app, addons=False):
    directory = app.directory
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    available(directory)
    configure_shortcuts(directory)
    prefs = {
        "toolkit.legacyUserProfileCustomizations.stylesheets": not addons,
        "browser.tabs.inTitlebar": int(app.modern_header and not addons),
        "sidebar.verticalTabs": False,
        "browser.shell.checkDefaultBrowser": False,
        "browser.aboutwelcome.enabled": False,
        "datareporting.healthreport.uploadEnabled": False,
        "app.shield.optoutstudies.enabled": False,
        "browser.newtabpage.activity-stream.feeds.telemetry": False,
        "browser.startup.page": 0,
        "browser.startup.homepage_override.mstone": "ignore",
        "browser.sessionstore.resume_from_crash": False,
        "browser.sessionstore.resume_session_once": False,
        "browser.link.open_newwindow": 2,
        "browser.link.open_newwindow.restriction": 0,
        "privacy.sanitize.sanitizeOnShutdown": not app.keep,
        "privacy.clearOnShutdown_v2.cookiesAndStorage": not app.keep,
        "browser.sessionstore.privacy_level": 0 if app.keep else 2,
    }
    content = "".join(f'user_pref("{k}", {json.dumps(v)});\n' for k, v in prefs.items())
    core.write(directory / "user.js", content)
    core.write(directory / "chrome/userChrome.css", window_styles(app))


def command(app, addons=False, install_ubo=False):
    args = browsers.prefix(app) + ["--new-instance", "--profile", str(app.directory)]
    if not core.WINDOWS:
        args += ["--class", app.key, "--name", app.key]
    target = browsers.UBO if install_ubo else ("about:addons" if addons else app.address)
    return args + ["--width", str(app.width), "--height", str(app.height), "--new-window", target]


def launch(uid, addons=False):
    with core.locked():
        app = core.load(uid)
        status = ublock(app) if app.require_ubo and not addons else "Aktivt"
        install = status == "Ej bekräftat" and app.browser.startswith("firefox")
        addons = addons or status != "Aktivt"
        if app.browser in browsers.FLATPAKS and not browsers.installed(app.browser):
            raise FileNotFoundError(f"Install {browsers.LABELS[app.browser]} first.")
        prepare(app, addons)
        env = dict(os.environ)
        if not core.WINDOWS:
            env.update(MOZ_APP_REMOTINGNAME=app.key, MOZ_DBUS_APP_NAME=app.key)
        child = subprocess.Popen(command(app, addons, install), env=env,
                                 start_new_session=not core.WINDOWS)
        core.write(app.directory / "fjader.pid", str(child.pid))
        return child, addons
