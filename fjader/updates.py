"""Look up the latest release on GitHub. Only runs when the user asks for it."""
from .language import tr
import json
import re
from http.client import HTTPException
from urllib.request import Request, urlopen
from . import __version__

LATEST = "https://api.github.com/repos/crowkie/fjader/releases/latest"
PAGE = "https://github.com/crowkie/fjader/releases/latest"


def parse(version):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", version)
    return tuple(map(int, match.groups())) if match else None


def newer():
    """Return the newer version number, or None when this one is current."""
    request = Request(LATEST, headers={"Accept": "application/vnd.github+json", "User-Agent": "Fjader"})
    try:
        with urlopen(request, timeout=8) as response:
            tag = json.loads(response.read(1024 * 1024))["tag_name"]
        latest = parse(tag)
        if latest is None:
            raise ValueError(tag)
    except (OSError, ValueError, KeyError, TypeError, HTTPException) as exc:
        raise OSError(tr("Could not check for updates. Try again later.")) from exc
    return ".".join(map(str, latest)) if latest > parse(__version__) else None


def message(version):
    if version:
        return tr("Fjäder {version} is available. You have {current}.").format(version=version, current=__version__)
    return tr("Fjäder {current} is the latest version.").format(current=__version__)
