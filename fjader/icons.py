"""Bounded icon import. No browser cookies or third-party favicon service."""
from html.parser import HTMLParser
from io import BytesIO
from urllib.parse import urljoin, urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, Request

from PIL import Image
from .core import url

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


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def fetch(address):
    parts = urlsplit(url(address))
    origin = f"{parts.scheme}://{parts.netloc}/"
    opener = build_opener(NoRedirect())

    def read(target, limit):
        request = Request(target, headers={"User-Agent": "Fjader/1.0"})
        with opener.open(request, timeout=5) as response:
            return response.read(limit)

    parser = Links()
    try:
        parser.feed(read(origin, 192 * 1024).decode("utf8", "ignore"))
    except (OSError, ValueError):
        pass
    for href in parser.icons[:4] + ["/favicon.ico"]:
        try:
            target = url(urljoin(origin, href))
            if urlsplit(target)[:2] == parts[:2]:
                return convert(read(target, LIMIT + 1))
        except (OSError, ValueError, Image.DecompressionBombError):
            continue
    raise ValueError("Hittade ingen läsbar ikon på samma ursprung. Välj en lokal fil.")
