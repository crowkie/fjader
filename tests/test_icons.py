from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from PIL import Image
from fjader import icons, core


class SiteIcons(TestCase):
    def test_redirect_rules(self):
        for target in ("https://www.example.org/start", "https://example.org:443/home"):
            self.assertTrue(icons.allowed("http://example.org", target))
        for target in ("http://example.org", "https://example.org:8888",
                       "https://other.example.org", "https://example.org.evil.test"):
            self.assertFalse(icons.allowed("https://example.org", target))

    def test_relative_icon_after_redirect(self):
        calls = []
        png = BytesIO()
        Image.new("RGB", (32, 32), "purple").save(png, "PNG")

        def read(request, timeout):
            calls.append(request.full_url)
            if len(calls) == 1:
                result = BytesIO(b'<link rel="icon" href="icon.png">')
                result.geturl = lambda: "https://www.example.org/en/"
                return result
            return BytesIO(png.getvalue())

        with patch("fjader.icons.build_opener") as opener:
            opener.return_value.open.side_effect = read
            data = icons.fetch("example.org/private?secret=hidden")
        self.assertEqual(calls, ["https://example.org/", "https://www.example.org/en/icon.png"])
        self.assertEqual(Image.open(BytesIO(data)).size, (32, 32))

    def test_ipv6_and_fragment(self):
        png = BytesIO()
        Image.new("RGB", (32, 32)).save(png, "PNG")
        with patch("fjader.icons.build_opener") as opener:
            read = opener.return_value.open
            read.side_effect = [
                BytesIO(b'<link rel="icon" href="https://[::1]/a b.png#icon">'),
                BytesIO(png.getvalue()),
            ]
            icons.fetch("https://[::1]/")
            self.assertEqual(read.call_args.args[0].full_url, "https://[::1]/a%20b.png#icon")

    def test_optional_extension(self):
        a = core.App(core.new_id(), "Sample", core.site_address("example.org"), core.new_id())
        self.assertFalse(a.require_ubo)
        self.assertEqual(a.address, "https://example.org")

    def test_svg_fetch(self):
        import base64
        from pathlib import Path
        svg = Path("se.fjader.Manager.svg").read_bytes()
        for href in (b"/logo.svg", b"data:image/svg+xml;base64," + base64.b64encode(svg)):
            with patch("fjader.icons.build_opener") as opener:
                opener.return_value.open.side_effect = [
                    BytesIO(b'<link rel="icon" href="' + href + b'">'), BytesIO(svg)]
                image = Image.open(BytesIO(icons.fetch("example.org")))
                self.assertEqual(image.size, (256, 256))
                self.assertIsNotNone(image.getbbox())

    def test_profile_cache(self):
        import sqlite3
        from pathlib import Path
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            db = sqlite3.connect(directory / "favicons.sqlite")
            db.executescript("""
                CREATE TABLE moz_pages_w_icons(id, page_url);
                CREATE TABLE moz_icons_to_pages(page_id, icon_id);
                CREATE TABLE moz_icons(id, data, icon_url);
                INSERT INTO moz_pages_w_icons VALUES(1, 'https://example.org/page');
                INSERT INTO moz_icons_to_pages VALUES(1, 7);
            """)
            buf = BytesIO()
            Image.new("RGB", (24, 24), "purple").save(buf, "PNG")
            small = BytesIO()
            Image.new("RGB", (16, 16), "purple").save(small, "PNG")
            db.execute("INSERT INTO moz_icons_to_pages VALUES(1, 6)")
            db.execute("INSERT INTO moz_icons VALUES(6, ?, 'https://cdn.example/small')", (small.getvalue(),))
            db.execute("INSERT INTO moz_icons VALUES(7, ?, 'https://cdn.example/icon')", (buf.getvalue(),))
            db.commit()
            db.execute("BEGIN EXCLUSIVE")
            try:
                with self.assertRaises(sqlite3.OperationalError):
                    icons.cached_icon("https://example.org", directory)
            finally:
                db.close()
            # The site's own icon wins. The largest one in the profile is the fallback.
            with patch("fjader.icons.site_icon", return_value=b"site"):
                self.assertEqual(icons.fetch("example.org", directory), b"site")
            with patch("fjader.icons.site_icon", side_effect=ValueError("no icon")):
                result = icons.fetch("example.org", directory)
                with self.assertRaises(ValueError):
                    icons.fetch("https://different.example", directory)
            self.assertEqual(Image.open(BytesIO(result)).size, (24, 24))
            self.assertIsNone(icons.cached_icon("https://different.example", directory))

    def test_manifest_icon_relative_to_manifest(self):
        import gzip
        png = BytesIO()
        Image.new("RGB", (192, 192), "green").save(png, "PNG")
        page = BytesIO(gzip.compress(b'<base href="/assets/"><link rel="manifest" href="app/site.webmanifest">'))
        page.headers = {"Content-Encoding": "gzip"}
        with patch("fjader.icons.build_opener") as opener:
            read = opener.return_value.open
            read.side_effect = [page, BytesIO(b'{"icons":[{"src":"https://other.example/x"},{"src":"../large.png"}]}'), BytesIO(png.getvalue())]
            data = icons.fetch("example.org")
            self.assertEqual([x.args[0].full_url for x in read.call_args_list],
                             ["https://example.org/", "https://example.org/assets/app/site.webmanifest",
                              "https://example.org/assets/large.png"])
            self.assertEqual(Image.open(BytesIO(data)).size, (192, 192))

    def test_http_error_is_visible(self):
        with patch("fjader.icons.build_opener") as opener:
            opener.return_value.open.side_effect = icons.HTTPError("https://example.org/", 403, "Forbidden", {}, None)
            with self.assertRaisesRegex(ValueError, "HTTP 403"):
                icons.fetch("example.org")

    def test_mail_uses_fixed_asset_without_signin(self):
        png = BytesIO()
        Image.new("RGB", (48, 48), "red").save(png, "PNG")
        with patch("fjader.icons.build_opener") as opener:
            read = opener.return_value.open
            read.return_value = BytesIO(png.getvalue())
            result = icons.fetch("https://mail.google.com/mail/?secret=hidden")
            self.assertEqual(read.call_count, 1)
            self.assertEqual(read.call_args.args[0].full_url, "https://ssl.gstatic.com/ui/v1/icons/mail/rfr/gmail.ico")
            self.assertEqual(Image.open(BytesIO(result)).size, (48,48))

    def test_google_apps_use_fixed_assets(self):
        for address, name in (("https://calendar.google.com/calendar/u/0/r?secret=hidden", "calendar_2020q4"),
                              ("https://docs.google.com/spreadsheets/d/secret/edit", "sheets_2020q4"),
                              ("docs.google.com", "docs_2020q4"),
                              ("https://www.google.com/maps/@57,12", "maps")):
            asset = icons.google_asset(address)
            self.assertEqual(asset, icons.GOOGLE_ASSETS.format(name))
            self.assertNotIn("secret", asset)
        for address in ("https://www.google.com/", "https://calendar.google.com.example.org/", "https://example.org/maps"):
            self.assertIsNone(icons.google_asset(address))

    def test_dns_failure_does_not_repeat_or_share(self):
        with patch("fjader.icons.build_opener") as opener:
            read = opener.return_value.open
            read.side_effect = icons.URLError(icons.socket.gaierror(-2, "unknown host"))
            with self.assertRaisesRegex(ValueError, "DNS"):
                icons.fetch("https://portal.example.org/")
            self.assertEqual(read.call_count, 1)

    def test_optional_lookup(self):
        for name in ("https://localhost", "https://127.0.0.1", "https://intranet.local"):
            with self.assertRaises(ValueError):
                icons.public_host(name)
        png = BytesIO()
        Image.new("RGB", (32,32), "purple").save(png, "PNG")
        with patch("fjader.icons.build_opener") as opener:
            read = opener.return_value.open
            read.return_value = BytesIO(png.getvalue())
            icons.external_icon("https://example.org/private?secret=hidden")
            self.assertEqual(read.call_args.args[0].full_url, "https://icons.duckduckgo.com/ip3/example.org.ico")
