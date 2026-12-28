import io
import json
import os
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from fjader import core, extensions, language, wolf


def addon(uid, name, version="1.0", **state):
    return {"id": uid, "type": "extension", "location": "app-profile", "version": version, "userDisabled": False,
            "defaultLocale": {"name": name, "description": name + " text"}, "icons": {"16": "small.png", "64": "big.png"}, **state}


def profile(folder, *addons):
    (folder/"extensions").mkdir(parents=True, exist_ok=True)
    picture = io.BytesIO()
    Image.new("RGBA", (64, 64), "red").save(picture, "PNG")
    for item in addons:
        if "/" not in item["id"]:
            with zipfile.ZipFile(folder/"extensions"/(item["id"] + ".xpi"), "w") as archive:
                archive.writestr("big.png", picture.getvalue())
                archive.writestr("version", item["version"])
    (folder/"extensions.json").write_text(json.dumps({"schemaVersion": 37, "addons": list(addons)}), encoding="utf-8")


class Extensions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        for name, value in (("BASE", base), ("APPS", base/"apps"), ("PROFILES", base/"profiles"), ("MENU", base/"menu")):
            self.enterContext(patch.object(core, name, value))
        self.enterContext(patch.object(language, "_active", "en"))
        self.everyday = base/"everyday"
        self.enterContext(patch.object(extensions, "roots", return_value=[
            ("firefox", self.everyday/"firefox"), ("librewolf", self.everyday/"librewolf"), ("zen", base/"missing")]))
        profile(self.everyday/"firefox/abc", addon("one@test", "One"), addon("{two}", "Two", "1.9"),
                addon("theme@test", "Theme", type="theme"), addon("../../bad", "Bad"),
                addon("system@test", "System", location="app-builtin"), addon("hidden@test", "Hidden", hidden=True))
        profile(self.everyday/"librewolf/Profiles/abc", addon("{two}", "Two", "1.10"), addon(extensions.UBO, "uBlock Origin"))
        self.app = core.App(core.new_id(), "Atlas", "https://example.org/", core.new_id(), browser="firefox")

    def ids(self, app=None):
        return {e.id: e.enabled for e in extensions.catalogue(app or self.app)}

    def test_only_real_extensions_are_listed(self):
        found = extensions.catalogue(self.app)
        self.assertEqual([e.id for e in found], [extensions.UBO, "one@test", "{two}"])
        self.assertEqual([(e.version, e.source) for e in found][2], ("1.10", "librewolf"))
        self.assertFalse(any(e.enabled for e in found))
        self.assertTrue(extensions.icon(found[1]).startswith(b"\x89PNG"))
        self.assertEqual(extensions.icon(replace(found[1], icon="missing.png")), b"")

    def test_choice_is_applied_once(self):
        before = {p: p.read_bytes() for p in self.everyday.rglob("*") if p.is_file()}
        folder = self.app.directory
        self.assertTrue(extensions.apply(self.app, {"one@test", "{two}", "unknown@test", "../../bad"}))
        self.assertEqual(sorted(p.name for p in (folder/"extensions").iterdir()), ["one@test.xpi", "{two}.xpi"])
        self.assertEqual(self.ids(), {extensions.UBO: False, "one@test": True, "{two}": True})
        self.assertFalse(extensions.apply(self.app, {"one@test", "{two}"}))
        for scan, blocked in ((1, 14), (0, 15)):
            wolf.prepare(self.app)
            prefs = (folder/"user.js").read_text(encoding="utf-8")
            self.assertIn(f'user_pref("extensions.startupScanScopes", {scan});', prefs)
            self.assertIn(f'user_pref("extensions.autoDisableScopes", {blocked});', prefs)
        # Not started yet, so taking it back removes the copy.
        self.assertTrue(extensions.apply(self.app, {"one@test"}))
        self.assertFalse((folder/"extensions/{two}.xpi").exists())
        self.assertEqual(before, {p: p.read_bytes() for p in self.everyday.rglob("*") if p.is_file()})

    def test_turning_off_keeps_the_extension(self):
        profile(self.app.directory, addon("one@test", "One"), addon("own@test", "Own"), addon("blocked@test", "Blocked", appDisabled=True))
        old = self.app.directory/"extensions/one@test.xpi"
        os.utime(old, (1, 1))
        self.assertEqual(self.ids(), {extensions.UBO: False, "blocked@test": False, "one@test": True, "own@test": True, "{two}": False})
        self.assertTrue(extensions.apply(self.app, {"own@test"}))
        saved = {a["id"]: a["userDisabled"] for a in extensions.read(self.app.directory)["addons"]}
        self.assertEqual(saved, {"one@test": True, "own@test": False, "blocked@test": False})
        self.assertGreater(old.stat().st_mtime, 1)
        self.assertTrue(extensions.apply(self.app, {"one@test", "own@test"}))
        self.assertTrue(self.ids()["one@test"])

    def test_librewolf_adds_ublock_itself(self):
        app = replace(self.app, browser="librewolf")
        item = extensions.catalogue(app)[0]
        self.assertEqual((item.id, item.enabled, item.locked), (extensions.UBO, True, True))
        self.assertFalse(extensions.apply(app, set()))

    def test_damaged_database(self):
        self.app.directory.mkdir(parents=True)
        for text in ("", "[]", "{", '{"addons": 5}', '{"addons": [null, 1, {"type": "extension"}]}'):
            (self.app.directory/"extensions.json").write_text(text, encoding="utf-8")
            self.assertEqual(len(self.ids()), 3)
