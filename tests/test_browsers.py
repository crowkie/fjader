import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from fjader import browsers, core, windows, wolf


class BrowserTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.enterContext(patch.multiple(core, BASE=base, APPS=base/"apps", PROFILES=base/"profiles",
                                         MENU=base/"menu"))
        self.enterContext(patch.dict(os.environ, XDG_CURRENT_DESKTOP="Test"))
        self.a = core.App(core.new_id(), "App", "https://example.org/", core.new_id())

    def test_isolation(self):
        a = self.a
        self.assertEqual(a.directory, core.PROFILES/a.profile)
        apps = [replace(a, browser=b) for b in browsers.LABELS]
        self.assertEqual(len({app.directory for app in apps}), 4)
        with self.assertRaises(ValueError):
            replace(a, browser="../any")

    def test_flatpak(self):
        with patch.object(core, "WINDOWS", False), patch("fjader.browsers.options", return_value=list(browsers.LABELS)):
            for name, appid in browsers.FLATPAKS.items():
                a = replace(self.a, browser=name)
                args = wolf.command(a)
                self.assertEqual(args[:2], ["flatpak", "run"])
                self.assertEqual([x for x in args if x.startswith("--filesystem=")],
                                 [f"--filesystem={a.directory}"])
                self.assertEqual(args[args.index(appid)+1], "--new-instance")
                self.assertEqual(args[args.index("--profile")+1], str(a.directory))

    def test_windows_args(self):
        a = replace(self.a, browser="firefox", name="One: test?")
        exe = r"C:\Program Files\Mozilla Firefox\firefox.exe"
        with patch.object(core, "WINDOWS", True), patch("fjader.browsers.prefix", return_value=[exe]):
            args = wolf.command(a)
            self.assertEqual(args[0], exe)
            self.assertNotIn("--class", args)
            self.assertNotIn("--name", args)
            self.assertNotIn("?", windows.app_link(a).name)
            self.assertEqual(windows.app_link(a).parent, core.MENU)

    @unittest.skipIf(core.WINDOWS, "Linux launcher")
    def test_firefox_first_launch(self):
        a = replace(self.a, browser="firefox", require_ubo=True)
        core.save(a)
        with patch("fjader.wolf.subprocess.Popen") as popen:
            popen.return_value.pid = os.getpid()
            for status, expected in (("Ej bekräftat", browsers.UBO), ("Inaktiverat", "about:addons"),
                                     ("Aktivt", a.address)):
                with patch("fjader.wolf.ublock", return_value=status):
                    wolf.launch(a.id)
                args = popen.call_args.args[0]
                self.assertEqual(args[0], "firefox")
                self.assertEqual(args[-1], expected)
            wolf.launch(a.id, True)
            self.assertEqual(popen.call_args.args[0][-1], "about:addons")

    @unittest.skipIf(core.WINDOWS, "Linux launcher")
    def test_cross_browser_delete(self):
        a = self.a
        b = replace(a, browser="firefox", id=core.new_id(), keep=True)
        for app in (a, b):
            core.save(app)
            wolf.prepare(app)
        wolf.remove(b, True)
        self.assertTrue(a.directory.is_dir())
        self.assertFalse(b.directory.exists())

    @unittest.skipUnless(core.WINDOWS, "Native Windows shortcuts")
    def test_start_menu(self):
        a = self.a
        core.save(a)
        link = windows.app_link(a)
        self.assertTrue(link.exists())
        from win32com.client import Dispatch
        item = Dispatch("WScript.Shell").CreateShortcut(str(link))
        self.assertIn(a.id, item.Arguments)
        self.assertNotIn(a.address, item.Arguments)
        self.assertTrue(item.TargetPath.lower().endswith("pythonw.exe"))
        b = replace(a, name="New name")
        core.save(b)
        self.assertFalse(link.exists())
        core.sync_entries(force=True)
        self.assertTrue((core.MENU/"Fjäder.lnk").exists())
        core.sync_entries(remove=True)
        self.assertFalse(list(core.MENU.glob("*.lnk")))
