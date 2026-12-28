import hashlib
import re
import runpy
import unittest
from pathlib import Path


class ReleaseLinks(unittest.TestCase):
    def test_site_files_match_their_version(self):
        # Browsers keep the site's files for a while. A changed file needs a new
        # address, or returning visitors see the new page with the old styling.
        page = Path("docs/index.html").read_text(encoding="utf-8")
        for name in ("style.css", "manager-en.png"):
            data = Path("docs", name).read_bytes()
            if name.endswith(".css"):
                data = data.replace(b"\r\n", b"\n")
            version = hashlib.sha256(data).hexdigest()[:8]
            self.assertEqual(re.findall(re.escape(name) + r"\?v=(\w+)", page), [version], name)

    def test_scoped_updates(self):
        release = runpy.run_path("packaging/release.py")
        update = release["release_text"]
        old = "1.3.2"
        new = "1.4.0"
        unrelated = (
            "Fixed for 1.3.2, 1.3.20 and 11.3.2. "
            "[Other](https://github.com/other/app/releases/tag/v1.3.2) "
            "https://example.org/Fjader-1.3.2.zip"
        )
        self.assertEqual(update(unrelated, new), unrelated)
        root = "https://github.com/crowkie/fjader/releases/"

        def example(version):
            return (
                f"[Fjäder {version}]({root}download/v{version}/Fjader-{version}.zip)\n"
                f'<a href="{root}tag/v{version}">Release</a>\n'
                f'<p class="eyebrow">Install · v{version}</p>\n'
                f"sudo pacman -U ./fjader-{version}-1-any.pkg.tar.zst\n"
                + unrelated
            )

        result = update(example(old), new)
        self.assertEqual(result, example(new))
        self.assertEqual(update(result, new), result)
