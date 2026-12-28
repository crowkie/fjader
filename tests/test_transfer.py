import json
import os
import tempfile
import unittest
from dataclasses import asdict, replace
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from fjader import browsers, core, transfer, updates, windows


def png(color):
    out = BytesIO()
    Image.new("RGB", (32, 32), color).save(out, "PNG")
    return out.getvalue()


class Transfer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "backup.json"
        self.enterContext(patch.dict(os.environ, XDG_CURRENT_DESKTOP="Test"))
        self.enterContext(patch.object(browsers, "installed", return_value=True))
        self.enterContext(patch.object(windows, "publish"))
        self.computer("old")
        self.a = core.App(core.new_id(), "Mail & café", "https://example.org/", core.new_id(), show_address=True)

    def computer(self, name):
        """Switch to an empty Fjäder installation."""
        base = self.root / name
        self.enterContext(patch.multiple(core, BASE=base, APPS=base/"apps", PROFILES=base/"profiles", MENU=base/"menu"))

    def test_roundtrip(self):
        shared = replace(self.a, id=core.new_id(), name="Shared")
        core.save(self.a, png("purple"))
        core.save(shared)
        core.write(self.a.directory / "cookies.sqlite", "secret-session")
        self.assertEqual(transfer.export_apps(self.file), 2)
        self.assertNotIn("secret-session", self.file.read_text())
        self.assertEqual(transfer.import_apps(self.file), (0, 2, 0))
        self.computer("new")
        self.assertEqual(transfer.import_apps(self.file), (2, 0, 0))
        self.assertEqual(core.apps(), [self.a, shared])
        self.assertTrue(self.a.icon.is_file())
        self.assertFalse(shared.icon.exists())
        self.assertFalse(self.a.directory.exists())

    def test_existing_apps_are_not_overwritten(self):
        core.save(self.a)
        transfer.export_apps(self.file)
        core.save(replace(self.a, name="Renamed"))
        self.assertEqual(transfer.import_apps(self.file), (0, 1, 0))
        self.assertEqual(core.load(self.a.id).name, "Renamed")

    def test_other_browser_variant(self):
        entry = asdict(replace(self.a, browser="zen-flatpak"))
        self.file.write_text(json.dumps({"format": "fjader-apps", "version": 1, "apps": [entry]}))
        with patch.object(browsers, "options", return_value=["librewolf", "firefox", "zen"]):
            transfer.import_apps(self.file)
        self.assertEqual(core.load(self.a.id).browser, "zen")
        with patch.object(browsers, "options", return_value=list(browsers.LABELS)), patch.object(
                browsers, "installed", side_effect=lambda b: b == "firefox-flatpak"):
            self.assertEqual(transfer.local_browser("firefox"), "firefox-flatpak")
            self.assertEqual(transfer.local_browser("zen"), "zen")

    def test_untrusted_entries(self):
        good = asdict(self.a)
        bad = [dict(good, id="../../evil"), dict(good, id=core.new_id(), address="javascript:1"),
               dict(good, id=core.new_id(), browser="chrome"), dict(good, id=core.new_id(), icon="not base64"),
               dict(good, id=core.new_id(), icon="bm90IGFuIGltYWdl"), None, "text", {}]
        self.file.write_text(json.dumps({"format": "fjader-apps", "version": 1, "apps": [*bad, good]}))
        self.assertEqual(transfer.import_apps(self.file), (1, 0, len(bad)))
        self.assertEqual(core.apps(), [self.a])

    def test_invalid_files(self):
        wrong = ["", "{", "[]", "null", '{"apps": []}', '{"format":"fjader-apps","version":1,"apps":{}}',
                 '{"format":"fjader-apps","version":"1","apps":[]}', '{"format":"fjader-apps","version":2,"apps":[]}']
        for text in wrong:
            self.file.write_text(text)
            with self.assertRaises(ValueError, msg=text):
                transfer.import_apps(self.file)
        with self.assertRaises(ValueError):
            transfer.export_apps(self.root / "empty.json")
        self.assertFalse((self.root / "empty.json").exists())


class Updates(unittest.TestCase):
    def check(self, body):
        with patch.object(updates, "urlopen", return_value=BytesIO(body)):
            return updates.newer()

    def test_versions(self):
        with patch.object(updates, "__version__", "1.3.3"):
            self.assertEqual(self.check(b'{"tag_name":"v1.10.0"}'), "1.10.0")
            for tag in (b"v1.3.3", b"v1.2.9"):
                self.assertIsNone(self.check(b'{"tag_name":"' + tag + b'"}'))
            self.assertIn("1.10.0", updates.message("1.10.0"))

    def test_failures(self):
        for body in (b"", b"[]", b"{}", b'{"tag_name":"Fjader2"}', b'{"tag_name":null}'):
            with self.assertRaises(OSError):
                self.check(body)
        with patch.object(updates, "urlopen", side_effect=TimeoutError), self.assertRaises(OSError):
            updates.newer()
