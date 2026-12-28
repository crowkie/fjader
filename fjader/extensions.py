"""Pick which of the user's installed extensions a web app uses.

Browsers keep every extension in one signed file. Fjäder copies only that file
from the everyday browser, never its settings, logins or history. The browser
itself checks the signature when it finds the file.
"""
from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
import re
import shutil
import time
import zipfile
from . import browsers, core
from .icons import render
from .language import tr

UBO = "uBlock0@raymondhill.net"
# Asks the browser to look for changed extension files at the next start only.
MARKER = "fjader-extensions"


@dataclass(frozen=True)
class Extension:
    id: str
    name: str
    description: str
    version: str
    file: Path
    source: str           # The browser it was found in, empty for the app's own.
    present: bool         # Already in the app's profile.
    enabled: bool
    icon: str = ""        # Path inside the extension file.
    locked: bool = False  # The browser decides, so the choice cannot change.


def roots():
    """Folders where each browser keeps the user's own profiles."""
    if core.WINDOWS:
        base = Path(os.environ.get("APPDATA", Path.home()/"AppData/Roaming"))
        return [("firefox", base/"Mozilla/Firefox"), ("librewolf", base/"librewolf"), ("zen", base/"zen")]
    home = Path.home()
    config = Path(os.environ.get("XDG_CONFIG_HOME") or home/".config")
    places = {"firefox": (".mozilla/firefox", "mozilla/firefox"),
              "librewolf": (".librewolf", "librewolf/librewolf"), "zen": (".zen", "zen")}
    found = []
    for name, (old, new) in places.items():
        sandbox = home/".var/app"/browsers.FLATPAKS[name + "-flatpak"]
        found += [(name, home/old), (name, config/new),
                  (name + "-flatpak", sandbox/old), (name + "-flatpak", sandbox/".config"/new)]
    return found


def read(profile):
    """Return the extension database of a profile, or an empty one."""
    try:
        data = json.loads((profile/"extensions.json").read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("addons"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"addons": []}


def entries(profile):
    for addon in read(profile)["addons"]:
        if not isinstance(addon, dict) or addon.get("type") != "extension" or addon.get("location") != "app-profile":
            continue
        uid = addon.get("id")
        if not isinstance(uid, str) or not re.fullmatch(r"[\w.@{}+-]{1,120}", uid) or addon.get("hidden"):
            continue
        file = profile/"extensions"/(uid + ".xpi")
        if file.is_file():
            yield uid, file, addon


def describe(uid, file, addon, **state):
    text = addon.get("defaultLocale")
    text = text if isinstance(text, dict) else {}
    images = addon.get("icons")
    sizes = {int(k): v for k, v in images.items() if str(k).isdigit() and isinstance(v, str)} if isinstance(images, dict) else {}
    icon = sizes[min(sizes, key=lambda size: (size < 48, abs(size - 48)))] if sizes else ""
    return Extension(uid, str(text.get("name") or uid), str(text.get("description") or ""),
                     str(addon.get("version") or ""), file, icon=icon.lstrip("/"), **state)


def newer(a, b):
    def parts(version):
        return [int(n) for n in re.findall(r"\d+", version)]
    return parts(a) > parts(b)


def catalogue(app):
    """List the app's own extensions together with those in the user's browsers."""
    own = {uid: describe(uid, file, addon, source="", present=True,
                         enabled=not (addon.get("userDisabled") or addon.get("softDisabled") or addon.get("appDisabled")),
                         locked=bool(addon.get("appDisabled")))
           for uid, file, addon in entries(app.directory)}
    found = {}
    for browser, root in roots():
        for profile in sorted(root.glob("*/extensions.json")) + sorted(root.glob("Profiles/*/extensions.json")):
            for uid, file, addon in entries(profile.parent):
                item = describe(uid, file, addon, source=browser, present=False, enabled=False)
                old = found.get(uid)
                if old is None or newer(item.version, old.version):
                    found[uid] = item
    for uid, item in found.items():
        if uid not in own:
            # Chosen earlier, but the app has not been started since.
            waiting = (app.directory/"extensions"/(uid + ".xpi")).is_file()
            # LibreWolf installs uBlock Origin by itself at the first start.
            automatic = uid == UBO and browsers.bundles_ublock(app.browser) and not waiting
            own[uid] = replace(item, present=waiting, enabled=waiting or automatic, locked=automatic)
    return sorted(own.values(), key=lambda e: (e.id != UBO, e.name.casefold()))


def note(app):
    """Explain what the choice affects."""
    text = tr("Choose which of your installed extensions {name} uses. Fjäder copies the extension only, "
              "not its settings. Changes apply the next time the app starts.").format(name=app.name)
    others = [a.name for a in core.apps(profile_of=app) if a.id != app.id and a.directory == app.directory]
    return text + tr(" · Shared with ") + ", ".join(others) if others else text


def caption(item):
    if item.locked:
        return tr("Added by LibreWolf") if item.enabled else tr("Blocked by the browser")
    if item.source:
        return tr("From {browser}").format(browser=browsers.LABELS[item.source]) + (
            " · " + item.description if item.description else "")
    return item.description


def icon(extension):
    """Return the picture inside the extension file as PNG, or nothing."""
    try:
        with zipfile.ZipFile(extension.file) as archive:
            if extension.icon and archive.getinfo(extension.icon).file_size <= 1_000_000:
                return render(archive.read(extension.icon), extension.icon.lower().endswith(".svg"))
    except (OSError, KeyError, ValueError, RuntimeError, ImportError, zipfile.BadZipFile):
        pass
    return b""


def apply(app, chosen):
    """Make the profile use the chosen ids. The browser applies it at the next start."""
    from .wolf import available
    with core.locked():
        profile = app.directory
        available(profile)
        data = read(profile)
        known = {a.get("id"): a for a in data["addons"] if isinstance(a, dict) and a.get("location") == "app-profile"}
        changed = edited = False
        for item in catalogue(app):
            wanted = item.id in chosen
            if item.locked or wanted == item.enabled:
                continue
            target = profile/"extensions"/(item.id + ".xpi")
            if item.id in known:
                # Keep the file, so the extension also keeps its settings.
                known[item.id].update(userDisabled=not wanted, softDisabled=False)
                os.utime(target, (time.time(), time.time()))
                edited = True
            elif wanted:
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                temporary = target.with_suffix(".part")
                shutil.copyfile(item.file, temporary)
                os.replace(temporary, target)
            else:
                target.unlink(missing_ok=True)
            changed = True
        if edited:
            core.write(profile/"extensions.json", json.dumps(data, ensure_ascii=False))
        if changed:
            core.write(profile/MARKER, "")
        return changed


def startup_prefs(profile):
    """Accept the chosen files once, then return to the browser's own defaults."""
    pending = (profile/MARKER).is_file()
    return {"extensions.startupScanScopes": 1 if pending else 0,
            "extensions.autoDisableScopes": 14 if pending else 15}
