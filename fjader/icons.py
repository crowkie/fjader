"""Bounded icon import. No browser cookies. External lookup requires a separate click."""
from .language import tr
import base64
import json
import gzip
from urllib.error import HTTPError, URLError
import socket
import ssl
import ipaddress
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET
from contextlib import closing
from urllib.parse import unquote_to_bytes
from html.parser import HTMLParser
from http.client import HTTPException
from time import monotonic
from io import BytesIO
from urllib.parse import urljoin, urlsplit, quote
from urllib.request import build_opener, HTTPRedirectHandler, Request

from PIL import Image, ImageDraw
from .core import site_address, url, write

LIMIT = 2 * 1024 * 1024


def too_dark(image):
    """Tell whether a logo would disappear against a dark list or taskbar."""
    small = image.copy()
    small.thumbnail((64, 64))
    total = light = solid = 0
    for r, g, b, alpha in zip(*[iter(small.tobytes())] * 4):
        total += alpha
        solid += alpha > 200
        # Relative luminance. This is a contrast of about 1.7:1 with the list.
        if .2126 * (r / 255) ** 2.2 + .7152 * (g / 255) ** 2.2 + .0722 * (b / 255) ** 2.2 > .05:
            light += alpha
    if not total:
        return False
    # A logo that fills its square brings its own background, so a small light
    # symbol is enough there. A transparent one needs more of it to show.
    needed = .03 if solid > .8 * small.width * small.height else .3
    return light < needed * total


def readable(data):
    """Put a light rounded tile behind a logo that is too dark to see."""
    with Image.open(BytesIO(data), formats=["PNG"]) as source:
        image = source.convert("RGBA")
    if not too_dark(image):
        return data
    image = image.crop(image.getchannel("A").getbbox())
    side = max(32, round(max(image.size) / .7))
    mask = Image.new("L", (side * 4, side * 4))
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, side * 4 - 1, side * 4 - 1), side * .9, fill=255)
    tile = Image.new("RGBA", (side, side), "#eff3fa")
    tile.alpha_composite(image, ((side - image.width) // 2, (side - image.height) // 2))
    tile.putalpha(mask.resize((side, side), Image.Resampling.LANCZOS))
    tile.thumbnail((256, 256), Image.Resampling.LANCZOS)
    out = BytesIO()
    tile.save(out, "PNG")
    return out.getvalue()


def improve(app):
    """Give an icon saved by an older version the same treatment."""
    try:
        old = app.icon.read_bytes()
        new = readable(old)
    except (OSError, ValueError, Image.DecompressionBombError):
        return False
    if new != old:
        write(app.icon, new)
    return new != old


# Google's apps send visitors without a login to a sign-in page. Their logos are
# public files on a separate host, so nothing about the user's address is sent.
GOOGLE_ASSETS = "https://www.gstatic.com/images/branding/product/2x/{}_96dp.png"
GOOGLE = {
    "calendar.google.com": "calendar_2020q4",
    "drive.google.com": "drive_2020q4",
    "docs.google.com": "docs_2020q4",
    "docs.google.com/document": "docs_2020q4",
    "docs.google.com/spreadsheets": "sheets_2020q4",
    "docs.google.com/presentation": "slides_2020q4",
    "docs.google.com/forms": "forms_2020q4",
    "sheets.google.com": "sheets_2020q4",
    "slides.google.com": "slides_2020q4",
    "forms.google.com": "forms_2020q4",
    "meet.google.com": "meet_2020q4",
    "chat.google.com": "chat_2020q4",
    "keep.google.com": "keep_2020q4",
    "contacts.google.com": "contacts_2022",
    "photos.google.com": "photos",
    "classroom.google.com": "classroom",
    "groups.google.com": "groups",
    "sites.google.com": "sites_2020q4",
    "voice.google.com": "voice_2020q4",
    "admin.google.com": "admin_2020q4",
    "maps.google.com": "maps",
    "www.google.com/maps": "maps",
    "mail.google.com/chat": "chat_2020q4",
}


def google_asset(address):
    """Find the fixed logo for a Google app. The address stays on this computer."""
    address = address.strip()
    parts = urlsplit(address if "://" in address else "https://" + address)
    host = (parts.hostname or "").lower()
    first = parts.path.strip("/").split("/")[0].lower()
    name = GOOGLE.get(f"{host}/{first}") or GOOGLE.get(host)
    if name:
        return GOOGLE_ASSETS.format(name)
    return "https://ssl.gstatic.com/ui/v1/icons/mail/rfr/gmail.ico" if host == "mail.google.com" else None


def convert(data, svg=False):
    return readable(render(data, svg))


def render(data, svg=False):
    if len(data) > LIMIT:
        raise ValueError(tr("Icons must be at most 2 MiB."))
    if svg or data.removeprefix(b"\xef\xbb\xbf").lstrip().startswith(b"<"):
        text = data.decode("utf-8-sig")
        if re.search(r"<!ENTITY|<\?xml-stylesheet|@import|xml:base", text, re.I):
            raise ValueError(tr("Unsupported SVG reference"))
        try:
            root = ET.fromstring(text)
        except ET.ParseError as exc:
            raise ValueError(tr("Invalid SVG")) from exc
        if root.tag not in ("svg", "{http://www.w3.org/2000/svg}svg"):
            raise ValueError(tr("Expected SVG"))
        for node in root.iter():
            if node.tag.split("}")[-1].lower() in {"script","image","foreignobject","feimage","animate","set"}:
                raise ValueError(tr("Use a static SVG"))
            for key, value in node.attrib.items():
                if key.split("}")[-1].lower() == "href" and not value.startswith("#"):
                    raise ValueError(tr("External resources unsupported"))
            for value in [node.text or "", *node.attrib.values()]:
                if re.search(r"url\((?!#)", value, re.I):
                    raise ValueError(tr("External resource"))

        try:
            if "PySide6.QtWidgets" in sys.modules:
                raise ImportError
            import cairo
        except ImportError:
            from PySide6.QtCore import QBuffer, QIODevice, QByteArray, Qt
            from PySide6.QtGui import QImage, QPainter
            from PySide6.QtSvg import QSvgRenderer
            renderer = QSvgRenderer(QByteArray(data))
            if not renderer.isValid():
                raise ValueError(tr("Invalid SVG"))
            renderer.setAspectRatioMode(Qt.AspectRatioMode.KeepAspectRatio)
            bitmap = QImage(256, 256, QImage.Format.Format_ARGB32)
            bitmap.fill(0)
            painter = QPainter(bitmap)
            renderer.render(painter)
            painter.end()
            buf = QBuffer()
            buf.open(QIODevice.OpenModeFlag.WriteOnly)
            bitmap.save(buf, "PNG")
            return bytes(buf.data())
        import gi
        gi.require_version("Rsvg", "2.0")
        from gi.repository import Rsvg, GLib
        try:
            handle = Rsvg.Handle.new_from_data(data)
        except GLib.Error as exc:
            raise ValueError(tr("Invalid SVG")) from exc
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, 256, 256)
        rect = Rsvg.Rectangle()
        rect.x = rect.y = 0
        rect.width = rect.height = 256
        handle.render_document(cairo.Context(surface), rect)
        out = BytesIO()
        surface.write_to_png(out)
        return out.getvalue()
    with Image.open(BytesIO(data), formats=["PNG", "ICO", "JPEG", "WEBP"]) as img:
        if img.width * img.height > 4096**2:
            raise ValueError(tr("Image too large."))
        img.thumbnail((256, 256), Image.Resampling.LANCZOS)
        out = BytesIO()
        img.convert("RGBA").save(out, "PNG")
        return out.getvalue()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.icons = []
        self.manifest = self.base = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        rel = (values.get("rel") or "").lower().split()
        if tag == "base" and not self.base:
            self.base = values.get("href")
        if tag == "link" and "manifest" in rel and not self.manifest:
            self.manifest = values.get("href")
        if tag == "link" and values.get("href") and {"icon", "apple-touch-icon", "mask-icon", "apple-touch-icon-precomposed"} & set(rel):
            self.icons.append(values["href"])


def allowed(source, target):
    """Allow the site's www alias and HTTPS upgrades, preserving custom ports."""
    before = urlsplit(url(source))
    after = urlsplit(url(target))
    if before.scheme == "https" and after.scheme != "https":
        return False
    if before.hostname != after.hostname:
        if before.hostname.removeprefix("www.") != after.hostname.removeprefix("www."):
            return False
    defaults = {"https": 443, "http": 80}
    if before.port in (None, defaults[before.scheme]):
        return after.port in (None, defaults[after.scheme])
    return before.port == after.port


class SiteRedirect(HTTPRedirectHandler):
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(req.full_url, newurl):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def cached_icon(address, directory):
    database = directory / "favicons.sqlite"
    if not database.is_file():
        return None
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=.25)) as db:
        parts = urlsplit(address)
        bare = parts.hostname.removeprefix("www.")
        for host in dict.fromkeys((parts.netloc, bare, "www." + bare)):
            root = parts.scheme + "://" + host + "/"
            if not allowed(address, root):
                continue
            rows = db.execute("""
                SELECT p.page_url, i.data FROM moz_pages_w_icons p
                JOIN moz_icons_to_pages m ON p.id=m.page_id
                JOIN moz_icons i ON i.id=m.icon_id
                WHERE p.page_url LIKE ? AND length(i.data) BETWEEN 1 AND ?
                UNION ALL SELECT ?,data FROM moz_icons WHERE icon_url=? AND length(data) BETWEEN 1 AND ?
                LIMIT 8""", (root+"%", LIMIT, root, root+"favicon.ico", LIMIT))
            found = []
            for page, data in rows:
                try:
                    if allowed(address, page):
                        found.append(convert(data))
                except (ValueError, OSError, Image.DecompressionBombError):
                    continue
            if found:
                return max(found, key=lambda data: Image.open(BytesIO(data)).width)


def public_host(address):
    host = urlsplit(site_address(address)).hostname.encode("idna").decode().lower()
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if (re.fullmatch(r"(?:[a-z0-9-]+[.])+[a-z]{2,63}", host)
                and host.split(".")[-1] not in {"localhost", "local", "lan", "home", "corp", "internal", "test", "arpa", "invalid"}):
            return host
    raise ValueError(tr("External icon lookup unavailable for this address."))


def external_icon(address):
    host = public_host(address)
    target = "https://icons.duckduckgo.com/ip3/" + host + ".ico"
    with build_opener(SiteRedirect()).open(Request(target), timeout=6) as response:
        return convert(response.read(LIMIT + 1))


def network_error(exc):
    cause = getattr(exc, "reason", exc)
    if isinstance(cause, socket.gaierror):
        return tr("DNS could not find this host. Check the spelling and your network.")
    if isinstance(cause, ssl.SSLCertVerificationError):
        return tr("The site certificate could not be verified.")
    if isinstance(cause, ssl.SSLError):
        return tr("A secure connection could not be established.")
    if isinstance(cause, TimeoutError):
        return tr("The site timed out.")
    if isinstance(cause, ConnectionRefusedError):
        return tr("The server refused the connection.")
    return tr("Site request failed") + f" ({type(cause).__name__}, code {getattr(cause, 'errno', '?')})."


def fetch(address, directory=None):
    """Ask the site first. The browser often keeps only a small variant."""
    try:
        return site_icon(address)
    except ValueError:
        if directory:
            try:
                cached = cached_icon(site_address(address), directory)
                if cached:
                    return cached
            except sqlite3.Error:
                pass
        raise


def site_icon(address):
    parts = urlsplit(site_address(address))
    origin = f"{parts.scheme}://{parts.netloc}/"
    opener = build_opener(SiteRedirect())
    deadline = monotonic() + 15

    def read(target, limit):
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise TimeoutError()
        request = Request(target, headers={"User-Agent": "Mozilla/5.0 (compatible; Fjader/1.1)"})
        with opener.open(request, timeout=min(remaining, 5)) as response:
            final = response.geturl() if hasattr(response, "geturl") else target
            if getattr(response, "headers", {}).get("Content-Encoding", "").lower() == "gzip":
                with gzip.GzipFile(fileobj=BytesIO(response.read(LIMIT + 1))) as stream:
                    return stream.read(limit), final
            return response.read(limit), final

    parser = Links()
    page = origin
    errors = (OSError, EOFError, ValueError, HTTPException, Image.DecompressionBombError)
    asset = google_asset(address)
    if asset:
        try:
            data, _ = read(asset, LIMIT + 1)
            return convert(data)
        except errors:
            pass
    reason = tr("No readable icon in the site response.")
    try:
        html, page = read(origin, 384 * 1024)
        parser.feed(html.decode("utf8", "ignore"))
        if parser.base:
            base = urljoin(page, parser.base)
            if allowed(page, base):
                page = base
    except HTTPError as exc:
        reason = (tr("The site redirects to another host or a sign-in page.")
                  if 300 <= exc.code < 400 else tr("Site returned HTTP {code}.").format(code=exc.code))
    except (URLError, TimeoutError) as exc:
        # Repeating the same DNS or TLS failure for every candidate wastes time.
        raise ValueError(network_error(exc)) from exc
    except errors as exc:
        reason = tr("Site request failed") + f" ({type(exc).__name__})."

    def candidates():
        yield from parser.icons[:24]
        if parser.manifest:
            try:
                target = urljoin(page, parser.manifest)
                if allowed(page, target):
                    raw, location = read(target, 256 * 1024)
                    manifest = json.loads(raw.decode("utf-8-sig"))
                    entries = manifest.get("icons") if isinstance(manifest, dict) else None
                    if isinstance(entries, list):
                        for entry in entries[:12]:
                            src = entry.get("src") if isinstance(entry, dict) else None
                            if isinstance(src, str) and src:
                                yield urljoin(location, src)
            except (*errors, RecursionError):
                pass
        yield from ("/favicon.ico", "/favicon.svg", "/apple-touch-icon.png",
                    "/favicon-32x32.png", "/favicon.png", "/icon.svg", "/icon.png")

    seen = set()
    for href in candidates():
        if monotonic() >= deadline or len(seen) >= 14:
            break
        try:
            if href.lower().startswith("data:image/"):
                header, _, payload = href.partition(",")
                raw = unquote_to_bytes(payload)
                return convert(base64.b64decode(raw, validate=True) if header.lower().endswith(";base64") else raw)
            target = urljoin(page, quote(href.strip(), safe=":/?#[]&=+%~@!$,;()-._"))
            if target in seen or not allowed(page, target):
                continue
            seen.add(target)
            data, _ = read(target, LIMIT + 1)
            return convert(data)
        except errors:
            continue
    raise ValueError(reason)
