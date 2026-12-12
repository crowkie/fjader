"""Bounded icon import. No browser cookies or third-party favicon service."""
from html.parser import HTMLParser
from http.client import HTTPException
from time import monotonic
from io import BytesIO
from urllib.parse import urljoin, urlsplit, quote
from urllib.request import build_opener, HTTPRedirectHandler, Request

from PIL import Image
from .core import site_address, url

LIMIT = 2 * 1024 * 1024


def convert(data, svg=False):
    if len(data) > LIMIT:
        raise ValueError("Ikonen får vara högst 2 MiB.")
    if svg:
        try:
            import cairo
        except ImportError:
            from PySide6.QtCore import QBuffer, QIODevice
            from PySide6.QtGui import QImage, QPainter
            from PySide6.QtSvg import QSvgRenderer
            renderer = QSvgRenderer(data)
            if not renderer.isValid():
                raise ValueError("Invalid SVG")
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
        from gi.repository import Rsvg
        handle = Rsvg.Handle.new_from_data(data)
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
            raise ValueError("För stor bild.")
        img.thumbnail((256, 256), Image.Resampling.LANCZOS)
        out = BytesIO()
        img.convert("RGBA").save(out, "PNG")
        return out.getvalue()


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.icons = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        rel = (values.get("rel") or "").lower().split()
        if tag == "link" and values.get("href") and {"icon", "apple-touch-icon"} & set(rel):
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


def fetch(address):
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
            return response.read(limit), final

    parser = Links()
    page = origin
    errors = (OSError, ValueError, HTTPException, Image.DecompressionBombError)
    try:
        html, page = read(origin, 384 * 1024)
        parser.feed(html.decode("utf8", "ignore"))
    except errors:
        pass
    seen = set()
    fallbacks = ["/favicon.ico", "/apple-touch-icon.png", "/favicon-32x32.png", "/favicon.png"]
    for href in parser.icons[:24] + fallbacks:
        if monotonic() >= deadline:
            break
        try:
            target = urljoin(page, quote(href.strip(), safe=":/?&=+%~@!$,;()-._"))
            if target in seen or not allowed(page, target):
                continue
            if len(seen) >= 6 and href not in fallbacks:
                continue
            seen.add(target)
            data, _ = read(target, LIMIT + 1)
            return convert(data)
        except errors:
            continue
    raise ValueError("No readable site icon found. Try the full site address or select a local PNG or SVG.")
