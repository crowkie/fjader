"""Firefox, LibreWolf and Zen profile preparation and startup."""
from .language import tr
import base64
from enum import Enum
import json
import os
import shutil
import subprocess
from pathlib import Path
from . import core, browsers, extensions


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
            raise ValueError(tr("This profile is starting or already in use. Close its windows first."))
    with (directory / ".parentlock").open("a") as lock:
        try:
            fcntl.lockf(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError(tr("Profile in use. Close its browser windows and try again.")) from None


def remove(app, purge):
    with core.locked():
        if core.load(app.id) != app:
            raise ValueError(tr("The app has changed. Open it again."))
        if purge:
            if any(a.directory == app.directory and a.id != app.id for a in core.apps(strict=True, profile_of=app)):
                raise ValueError(tr("Other apps use this profile."))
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


class ExtensionState(str, Enum):
    # Keep legacy string values for callers of ublock().
    ACTIVE = "Aktivt"
    DISABLED = "Inaktiverat"
    UNKNOWN = "Ej bekräftat"


def ublock(app) -> ExtensionState:
    try:
        data = json.loads((app.directory / "extensions.json").read_text(encoding="utf-8"))
        for addon in data["addons"]:
            if isinstance(addon, dict) and addon.get("id") == "uBlock0@raymondhill.net":
                if addon.get("active") is True and not any(
                        addon.get(flag) for flag in ("userDisabled", "appDisabled", "softDisabled")):
                    return ExtensionState.ACTIVE
                return ExtensionState.DISABLED
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return ExtensionState.UNKNOWN


def extension_info(app):
    state = ublock(app)
    if state == ExtensionState.ACTIVE:
        return tr("On automatically in this profile"), False
    if state == ExtensionState.DISABLED:
        return tr("Disabled in this profile. Enable it in Manage extensions."), False
    if not browsers.bundles_ublock(app.browser):
        return tr("Not confirmed in this profile. Installation is optional."), True
    return tr("LibreWolf normally includes uBlock Origin. Check this profile after first launch."), False


# LibreWolf 162 browser.xhtml command IDs. These apply only to managed profiles.
WINDOW_SHORTCUTS = (
    "key_newNavigatorTab",                         # Ctrl+T
    "key_newNavigatorTabContainer",                # Ctrl+Alt+T
    "key_restoreLastClosedTabOrWindowOrSession",   # Ctrl+Shift+T
    "key_newNavigator",                            # Ctrl+N
    "key_undoCloseWindow",                         # Ctrl+Shift+N
    "key_privatebrowsing",                         # Ctrl+Shift+P
)


# Zen reads the same file but adds commands for windows, spaces, split view
# and its sidebar. None of them have a visible way back in an app window.
ZEN_SHORTCUTS = (
    "zen-new-unsynced-window", "zen-new-little-window", "zen-new-empty-split-view",
    "zen-split-view-grid", "zen-split-view-vertical", "zen-split-view-horizontal",
    "zen-compact-mode-toggle", "zen-compact-mode-show-sidebar", "zen-toggle-sidebar",
    "zen-library-toggle", "zen-workspace-forward", "zen-workspace-backward",
)

# Skip the welcome tour, keep one toolbar at the top for the app name and
# address, and never mirror or restore tabs between app windows.
ZEN_PREFS = {
    "zen.welcome-screen.seen": True,
    "zen.watermark.enabled": False,
    "zen.view.use-single-toolbar": False,
    "zen.view.hide-window-controls": False,
    "zen.theme.content-element-separation": 0,
    "zen.urlbar.open-on-startup": False,
    "zen.window-sync.enabled": False,
    "zen.session-store.restore-unsynced-windows": False,
    "zen.workspaces.continue-where-left-off": False,
    "zen.updates.show-update-notification": False,
}


def configure_shortcuts(directory, shortcuts=WINDOW_SHORTCUTS):
    # Gecko CustomKeys uses an empty object to clear a built-in shortcut.
    path = directory / "customKeys.json"
    try:
        keys = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        keys = {}
    if not isinstance(keys, dict):
        raise ValueError(tr("The profile has an invalid customKeys.json. The file was left unchanged."))
    if any(keys.get(key) != {} for key in shortcuts):
        keys.update({key: {} for key in shortcuts})
        core.write(path, json.dumps(keys, ensure_ascii=False, indent=2))


def stylesheet(app):
    # Zen keeps its tabs and address bar in other containers than Firefox.
    layout = "zen.css" if browsers.family(app.browser) == "zen" else "window.css"
    return "".join((core.ROOT / name).read_text(encoding="utf-8") for name in (layout, "bar.css"))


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
    return variables + stylesheet(app)


# AniList has its own theme switch, independent of prefers-color-scheme.
ANILIST = """/* Fjäder: AniList */
@-moz-document domain("anilist.co") {
  :root:not(.site-theme-dark):not(.site-theme-contrast),
  body:not(.site-theme-dark):not(.site-theme-contrast),
  #app:not(.site-theme-dark):not(.site-theme-contrast) {
    color-scheme: dark !important;
    --color-background: 11,22,34 !important;
    --color-foreground: 21,31,46 !important;
    --color-foreground-grey: 15,22,31 !important;
    --color-foreground-grey-dark: 10,16,23 !important;
    --color-foreground-blue: 15,22,31 !important;
    --color-text: 190,204,226 !important;
    --color-text-light: 156,173,196 !important;
    --color-text-lighter: 139,160,184 !important;
    --color-shadow: 0,5,15 !important;
  }
}
/* End Fjäder: AniList */
"""

# Miruro shows an open hand over its banner, poster rows and menu, since they can
# be dragged. Use the normal pointers there, and keep the closed hand for a drag.
MIRURO = r"""/* Fjäder: Miruro */
@-moz-document regexp("https://([^/]+\\.)?miruro\\.[a-z]+(/.*)?") {
  .hero:not(.dragging),
  .inertia-rail:not(.dragging),
  [data-pill-axis]:not([data-pill-dragging], [data-pill-dragging] *) { cursor: default !important; }
  :is(.hero, .inertia-rail):not(.dragging) :is(a[href], button, [role="button"]),
  :is(a[href], button, [role="button"])[data-pill-axis]:not([data-pill-dragging], [data-pill-dragging] *) { cursor: pointer !important; }
}
/* End Fjäder: Miruro */
"""


def site_style(address):
    host = core.urlsplit(address).hostname or ""
    if host == "anilist.co" or host.endswith(".anilist.co"):
        return ANILIST
    # The site moves between top-level domains, such as .tv and .cx.
    if host.split(".")[-2:-1] == ["miruro"]:
        return MIRURO
    return ""


def content_style(directory, address):
    path = directory / "chrome/userContent.css"
    original = path.read_bytes() if path.exists() else b""
    existing = original
    for style in (ANILIST, MIRURO):
        existing = existing.removesuffix(("\n" + style).encode())
    style = site_style(address)
    if style:
        existing += ("\n" + style).encode()
    if original != existing:
        core.write(path, existing)


def update_chrome(app):
    """Reuse the generated style only if the inputs and output still match."""
    from hashlib import sha256
    path = app.directory / "chrome/userChrome.css"
    icon = app.icon.read_bytes() if app.icon.is_file() else b""
    prefix = sha256(b"v1" + json.dumps(app.name).encode() + b"\0" +
                    stylesheet(app).encode() + b"\0" + icon)
    def tagged(css):
        digest = prefix.copy()
        digest.update(css)
        return b"/* " + digest.hexdigest().encode() + b" */\n" + css

    if path.is_file():
        previous = path.read_bytes()
        if previous == tagged(previous.partition(b"\n")[2]):
            return
    core.write(path, tagged(window_styles(app).encode()))


def prepare(app, addons=False):
    directory = app.directory
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    available(directory)
    zen = browsers.family(app.browser) == "zen"
    configure_shortcuts(directory, WINDOW_SHORTCUTS + (ZEN_SHORTCUTS if zen else ()))
    prefs = {
        # Read by the generated stylesheet through a -moz-pref media query.
        "fjader.show-address": app.show_address,
        "toolkit.legacyUserProfileCustomizations.stylesheets": not addons,
        "browser.tabs.inTitlebar": int(app.modern_header and not addons),
        # On Windows the tips of the window buttons cover the page, and no style
        # sheet reaches them. This also turns off the tips of the websites.
        "browser.chrome.toolbar_tips": addons or not core.WINDOWS,
        "sidebar.verticalTabs": False,
        "browser.shell.checkDefaultBrowser": False,
        "browser.aboutwelcome.enabled": False,
        "browser.translations.automaticallyPopup": False,
        "privacy.resistFingerprinting": False,
        "privacy.resistFingerprinting.pbmode": False,
        "privacy.spoof_english": 1,
        "browser.startup.couldRestoreSession.count": -1,
        "ui.systemUsesDarkTheme": 1,
        "layout.css.prefers-color-scheme.content-override": 0,
        "browser.newtabpage.activity-stream.asrouter.userprefs.cfr.addons": False,
        "browser.newtabpage.activity-stream.asrouter.userprefs.cfr.features": False,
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
        "places.history.enabled": app.keep,
        "privacy.clearOnShutdown_v2.browsingHistoryAndDownloads": not app.keep,
        "privacy.clearOnShutdown.history": not app.keep,
        "privacy.clearOnShutdown.cookies": not app.keep,
        "browser.sessionstore.privacy_level": 0 if app.keep else 2,
    }
    if zen:
        prefs.update(ZEN_PREFS)
    prefs.update(extensions.startup_prefs(directory))
    content = "".join(f'user_pref("{k}", {json.dumps(v)});\n' for k, v in prefs.items())
    prefs_path = directory / "user.js"
    if not prefs_path.is_file() or prefs_path.read_bytes() != content.encode():
        core.write(prefs_path, content)
    (directory / extensions.MARKER).unlink(missing_ok=True)
    update_chrome(app)
    content_style(directory, app.address)


def command(app, addons=False, install_ubo=False):
    args = browsers.prefix(app) + ["--new-instance", "--profile", str(app.directory)]
    if not core.WINDOWS:
        args += ["--class", app.key, "--name", app.key]
    target = browsers.UBO if install_ubo else ("about:addons" if addons else app.address)
    return args + ["--width", str(app.width), "--height", str(app.height), "--new-window", target]


def launch(uid, addons=False, measure=None, *, diagnostic_blank=False, install_ubo=False):
    with core.locked():
        app = core.load(uid)
        status = ublock(app) if app.require_ubo and not addons else ExtensionState.ACTIVE
        # Only a deliberate click in the extension dialog may open Mozilla Add-ons.
        install = install_ubo and not browsers.bundles_ublock(app.browser) and ublock(app) == ExtensionState.UNKNOWN
        addons = addons or install_ubo or status != ExtensionState.ACTIVE
        if app.browser in browsers.FLATPAKS and not browsers.installed(app.browser):
            raise FileNotFoundError(tr("Install {browser} or choose another browser.").format(browser=browsers.LABELS[app.browser]))
        prepare(app, addons)
        env = dict(os.environ)
        if not core.WINDOWS:
            env.update(MOZ_APP_REMOTINGNAME=app.key, MOZ_DBUS_APP_NAME=app.key)
        args = command(app, addons, install)
        if diagnostic_blank and not addons:
            args[-1] = "about:blank"
        if measure:
            measure(tr("Profile ready, starting browser"))
        try:
            child = subprocess.Popen(args, env=env, start_new_session=not core.WINDOWS)
        except FileNotFoundError as exc:
            raise FileNotFoundError(tr("Install {browser} or choose another browser.").format(
                browser=browsers.LABELS[app.browser])) from exc
        if measure:
            measure(tr("Browser process created"))
        core.write(app.directory / "fjader.pid", str(child.pid))
        if core.WINDOWS and not addons:
            from . import windows
            windows.attach_taskbar(app, child.pid, measure)
        return child, addons
