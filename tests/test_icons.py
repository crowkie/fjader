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

    def test_optional_extension(self):
        a = core.App(core.new_id(), "Sample", core.site_address("example.org"), core.new_id())
        self.assertFalse(a.require_ubo)
        self.assertEqual(a.address, "https://example.org")
