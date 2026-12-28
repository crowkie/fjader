"""Back up app settings and icons to one file. Browser profiles stay out of it."""
from .language import tr
import base64
import binascii
import json
from dataclasses import asdict, replace
from . import browsers, core, icons

FORMAT = "fjader-apps"
VERSION = 1
LIMIT = 64 * 1024 * 1024
MAX_APPS = 500


def export_apps(path):
    """Write all readable apps and return how many were included."""
    entries = []
    for app in core.apps():
        entry = asdict(app)
        if app.icon.is_file():
            entry["icon"] = base64.b64encode(app.icon.read_bytes()).decode("ascii")
        entries.append(entry)
    if not entries:
        raise ValueError(tr("There are no apps to export."))
    core.write(path, json.dumps({"format": FORMAT, "version": VERSION, "apps": entries}, indent=2))
    return len(entries)


def local_browser(browser):
    """Prefer the same browser, then its native or Flatpak counterpart."""
    base = browsers.family(browser)
    choices = [b for b in (browser, base, base + "-flatpak") if b in browsers.options()]
    return next((b for b in choices if browsers.installed(b)), choices[0])


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    try:
        if len(raw) > LIMIT:
            raise ValueError
        data = json.loads(raw.decode("utf-8-sig"))
        if data["format"] != FORMAT or not isinstance(data["apps"], list) or len(data["apps"]) > MAX_APPS:
            raise ValueError
        version = data["version"]
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise ValueError(tr("This is not a Fjäder backup file.")) from exc
    if type(version) is not int or version > VERSION:
        raise ValueError(tr("This backup was made by a newer Fjäder version."))
    return data["apps"]


def import_apps(path):
    """Add apps that are missing here. Return the added, existing and invalid counts."""
    added = existing = invalid = 0
    chosen = {}
    for entry in read(path):
        try:
            if not isinstance(entry, dict):
                raise ValueError
            app = core.app_from_config(entry)
            if (core.APPS / (app.id + ".json")).exists():
                existing += 1
                continue
            if app.browser not in chosen:
                chosen[app.browser] = local_browser(app.browser)
            app = replace(app, browser=chosen[app.browser])
            image = entry.get("icon")
            # Icons go through the same decoder as files picked in the editor.
            image = icons.convert(base64.b64decode(image, validate=True)) if isinstance(image, str) else None
            core.save(app, image, refresh=False)
            added += 1
        except (ValueError, OSError, binascii.Error, icons.Image.DecompressionBombError):
            invalid += 1
    if added:
        core.refresh_menu()
    return added, existing, invalid


def summary(result):
    added, existing, invalid = result
    parts = [tr("Imported apps: {count}.").format(count=added)]
    if existing:
        parts.append(tr("Already here: {count}.").format(count=existing))
    if invalid:
        parts.append(tr("Could not be imported: {count}.").format(count=invalid))
    if added:
        parts.append(tr("Sign in again in each app. Backups never contain logins."))
    return " ".join(parts)
