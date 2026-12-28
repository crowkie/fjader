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

    def test_every_layout_gets_the_title_bar_look(self):
        for browser in ("firefox", "librewolf", "zen"):
            css = wolf.window_styles(replace(self.a, browser=browser))
            self.assertIn("var(--fjader-bar)", css, browser)
            self.assertIn("--fjader-bar:", css, browser)

    def test_loading_messages_are_hidden(self):
        # Every family needs the rule. Link addresses use the type "overLink".
        for name in ("window.css", "zen.css"):
            css = (core.ROOT / name).read_text(encoding="utf-8")
            self.assertIn('#statuspanel[type="status"] { display: none !important; }', css, name)

    def test_isolation(self):
        a = self.a
        self.assertEqual(a.directory, core.PROFILES/a.profile)
        apps = [replace(a, browser=b) for b in browsers.LABELS]
        self.assertEqual(len({app.directory for app in apps}), len(browsers.LABELS))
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

    def test_zen_profile(self):
        a = replace(self.a, browser="zen")
        wolf.prepare(a)
        prefs = (a.directory / "user.js").read_text()
        self.assertIn('user_pref("zen.welcome-screen.seen", true)', prefs)
        self.assertIn('user_pref("zen.view.use-single-toolbar", false)', prefs)
        self.assertIn("#zen-appcontent-navbar-container", (a.directory / "chrome/userChrome.css").read_text())
        self.assertIn("zen-new-little-window", (a.directory / "customKeys.json").read_text())
        for browser in ("firefox", "librewolf"):
            other = replace(self.a, browser=browser)
            wolf.prepare(other)
            for name in ("user.js", "customKeys.json", "chrome/userChrome.css"):
                self.assertNotIn("zen", (other.directory / name).read_text())

    @unittest.skipIf(core.WINDOWS, "Linux commands")
    def test_zen_command(self):
        for available, expected in ((("zen-browser", "zen"), "zen-browser"), (("zen",), "zen"), ((), "zen-browser")):
            with patch("fjader.browsers.shutil.which", side_effect=lambda name, found=available: name if name in found else None):
                self.assertEqual(browsers.prefix(replace(self.a, browser="zen")), [expected])
                self.assertEqual(browsers.installed("zen"), bool(available))

    def test_show_address(self):
        for value in (False, True):
            wolf.prepare(replace(self.a, show_address=value))
            self.assertIn(f'"fjader.show-address", {str(value).lower()}', (self.a.directory / "user.js").read_text())

    @unittest.skipIf(core.WINDOWS, "Linux launcher")
    def test_missing_browser_and_app(self):
        core.save(replace(self.a, browser="firefox"))
        with patch("fjader.wolf.subprocess.Popen", side_effect=FileNotFoundError(2, "firefox")):
            with self.assertRaisesRegex(FileNotFoundError, "Firefox"):
                wolf.launch(self.a.id)
        with self.assertRaisesRegex(ValueError, "no longer|finns inte"):
            core.load(core.new_id())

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
            for status, expected in (("Ej bekräftat", "about:addons"), ("Inaktiverat", "about:addons"),
                                     ("Aktivt", a.address)):
                with patch("fjader.wolf.ublock", return_value=status):
                    wolf.launch(a.id)
                args = popen.call_args.args[0]
                self.assertEqual(args[0], "firefox")
                self.assertEqual(args[-1], expected)
            wolf.launch(a.id, True, install_ubo=True)
            self.assertEqual(popen.call_args.args[0][-1], browsers.UBO)
            self.assertIn(str(a.directory), popen.call_args.args[0])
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
        self.assertEqual(link.stem, a.name)
        legacy = link.with_name(f"{a.name} [{a.id[:12]}].lnk")
        link.rename(legacy)
        core.sync_entries(force=True)
        self.assertFalse(legacy.exists())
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

    def test_windows_lock_cleanup(self):
        from unittest.mock import Mock
        crt = Mock()
        with patch.dict("sys.modules", msvcrt=crt), patch.object(core, "WINDOWS", True):
            with self.assertRaises(RuntimeError):
                with core.locked():
                    raise RuntimeError
            self.assertEqual([call.args[1] for call in crt.locking.call_args_list],
                             [crt.LK_LOCK, crt.LK_UNLCK])
            crt.locking.side_effect = OSError
            with self.assertRaisesRegex(OSError, "Fjäder"):
                with core.locked():
                    self.fail("Lock failed")

    def test_windows_icon_padding(self):
        from PIL import Image
        from unittest.mock import DEFAULT
        self.a.icon.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (128, 64), "red").save(self.a.icon)
        with patch.multiple(windows, shortcut=DEFAULT, shortcut_identity=DEFAULT, remove_links=DEFAULT):
            windows.publish(self.a)
        with Image.open(self.a.icon.with_suffix(".ico")) as image:
            self.assertEqual(image.getbbox(), (0, 64, 256, 192))

    def test_windows_profile_match(self):
        a = self.a
        self.assertTrue(windows.matches_profile(["browser", "--profile", str(a.directory)], a.directory))
        self.assertFalse(windows.matches_profile(["browser", "-profile", str(a.directory)+"2"], a.directory))
        self.assertFalse(windows.matches_profile(["browser", str(a.directory)], a.directory))
        self.assertNotEqual(windows.app_id(a), windows.app_id(replace(a, id=core.new_id())))

    def test_managed_content(self):
        path = self.a.directory / "chrome/userContent.css"
        core.write(path, "/* personal */")
        for _ in range(2):
            wolf.content_style(self.a.directory, "https://anilist.co/")
        self.assertEqual(path.read_text().count("@-moz-document"), 1)
        # Moving the app to another site swaps the style.
        for address in ("https://miruro.cx/", "https://www.miruro.tv/watch"):
            wolf.content_style(self.a.directory, address)
            self.assertEqual(path.read_text(), "/* personal */\n" + wolf.MIRURO)
        for address in ("https://notanilist.co/", "https://notmiruro.cx/", "https://miruro.example.org/"):
            wolf.content_style(self.a.directory, address)
            self.assertEqual(path.read_text(), "/* personal */")

    def test_auto_icon_respects_manual_selection(self):
        a = replace(self.a, auto_icon=True)
        core.save(a)
        with patch("fjader.icons.cached_icon", return_value=b"cached"), patch.object(windows,"publish") as publish:
            self.assertTrue(windows.adopt_cached_icon(a))
            self.assertEqual(a.icon.read_bytes(), b"cached")
            publish.assert_called_once_with(a)
            core.write(a.icon, b"manual")
            self.assertFalse(windows.adopt_cached_icon(a))
            self.assertEqual(a.icon.read_bytes(), b"manual")

    def test_style_cache(self):
        a = self.a
        wolf.prepare(a)
        css = a.directory / "chrome/userChrome.css"
        expected = css.read_bytes()
        with patch.object(wolf, "window_styles", side_effect=AssertionError), patch.object(core,"write",side_effect=AssertionError):
            wolf.prepare(a)
        css.write_bytes(expected + b"oops")
        wolf.prepare(a)
        self.assertEqual(css.read_bytes(), expected)
        wolf.prepare(replace(a, name="New name"))
        self.assertIn(b"New name", css.read_bytes())
        wolf.prepare(a)
        self.assertEqual(css.read_bytes(), expected)

    def test_skip_unchanged_windows_links(self):
        core.MENU.mkdir(parents=True, exist_ok=True)
        (core.MENU/"Fjäder.lnk").touch()
        (core.MENU/"App.lnk").touch()
        with patch.object(core,"apps",return_value=[self.a]), patch.object(windows,"owns",return_value=True), patch.object(windows,"publish") as publish:
            windows.sync(False)
            publish.assert_not_called()
            (core.MENU/"App.lnk").unlink()
            windows.sync(False)
            publish.assert_called_once_with(self.a)

    def test_profile_extension_status(self):
        import json
        for browser in browsers.LABELS:
            a = replace(self.a, browser=browser)
            a.directory.mkdir(parents=True, exist_ok=True)
            data = a.directory / "extensions.json"
            data.write_text('{"addons":[]}')
            self.assertEqual(wolf.extension_info(a)[1], not browser.startswith("librewolf"))
            addon = {"id": "uBlock0@raymondhill.net", "active": True}
            for disabled in (True, False):
                addon["userDisabled"] = disabled
                data.write_text(json.dumps({"addons": [{}, addon]}))
                self.assertEqual(wolf.ublock(a), "Inaktiverat" if disabled else "Aktivt")
                self.assertFalse(wolf.extension_info(a)[1])
