import json
import os
import re
import subprocess
import tempfile
import unittest
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from fjader import browsers, core, icons, palette, wolf


class TestFjader(unittest.TestCase):
    def setUp(self):
        desktop = patch.dict(os.environ, XDG_CURRENT_DESKTOP="Test")
        desktop.start()
        self.addCleanup(desktop.stop)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name) / "Test katalog"
        paths = patch.multiple(core, BASE=base, PROFILES=base/"profiles", APPS=base/"apps",
                               MENU=base/"applications", LAUNCHER=base/"Fjäder app")
        paths.start()
        self.addCleanup(paths.stop)
        self.a = core.App(core.new_id(), 'Möte & café', 'https://example.org/a?x=%22&y=3', core.new_id())

    def test_future_and_corrupt_files(self):
        from dataclasses import asdict
        core.save(self.a)
        future = replace(self.a, id=core.new_id(), name="Future")
        path = core.APPS / (future.id + ".json")
        core.write(path, json.dumps(dict(asdict(future), new_field={"keep": True})))
        for text in ("{", "null", json.dumps(asdict(self.a)), '[]'):
            core.write(core.APPS / (core.new_id() + ".json"), text)
        bad = replace(self.a, id=core.new_id())
        core.write(core.APPS / (bad.id + ".json"), json.dumps(dict(asdict(bad), keep="false")))
        with self.assertLogs("fjader.core", level="WARNING"):
            self.assertEqual(core.apps(), [future, self.a])
            core.save(replace(future, name="Edited"))
        self.assertEqual(json.loads(path.read_text())["new_field"], {"keep": True})
        with self.assertRaises(ValueError):
            wolf.remove(self.a, True)
        self.assertEqual(core.load(self.a.id), self.a)

    def test_interrupted_write(self):
        path = core.BASE / "settings"
        core.write(path, "old")
        for operation in ("fsync", "replace"):
            with patch("fjader.core.os." + operation, side_effect=OSError):
                with self.assertRaises(OSError):
                    core.write(path, "new")
            self.assertEqual(path.read_text(), "old")
            self.assertEqual(list(core.BASE.iterdir()), [path])

    def test_roundtrip(self):
        a = self.a
        core.save(a)
        self.assertEqual(core.apps(), [a])
        subprocess.run(["desktop-file-validate", a.desktop], check=True)
        self.assertNotIn(a.address, a.desktop.read_text())
        self.assertIn(a.key, a.desktop.read_text())
        self.assertEqual((a.desktop.stat().st_mode & 0o777), 0o600)
        b = replace(a, name='Ny app', width=900)
        core.save(b)
        self.assertEqual(core.load(a.id), b)
        self.assertIn("Name=Ny app", b.desktop.read_text())
        wolf.remove(b, False)
        self.assertFalse(a.desktop.exists())
        self.assertFalse(core.apps())

    def test_menu_repair(self):
        a = self.a
        core.save(a)
        other = core.MENU / "WebApp-Demo.desktop"
        other.write_text("[Desktop Entry]\nType=Application\nName=" + a.name + "\nExec=true\n")
        with patch("fjader.core.refresh_menu") as refresh:
            core.sync_entries()
            refresh.assert_called_once_with(full=False)
            self.assertIn(f"Name={a.name} (Fjäder)\n", a.desktop.read_text())
            subprocess.run(["desktop-file-validate", a.desktop], check=True)
            core.sync_entries()
            refresh.assert_called_once()
            a.desktop.unlink()
            core.sync_entries()
            self.assertTrue(a.desktop.exists())
            self.assertTrue(other.exists())
            self.assertEqual(core.load(a.id), a)
            other.unlink()
            core.sync_entries()
            self.assertIn(f"Name={a.name}\n", a.desktop.read_text())

    def test_live_sync(self):
        core.save(self.a)
        path = self.a.desktop
        original = path.read_bytes()
        with patch("fjader.core.time.sleep", side_effect=lambda _: self.assertFalse(path.exists())):
            core.sync_entries(force=True)
        self.assertEqual(original, path.read_bytes())
        with patch("fjader.core.time.sleep", side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                core.sync_entries(force=True)
        self.assertEqual(original, path.read_bytes())

    def test_kde_sync(self):
        with patch.dict(os.environ, XDG_CURRENT_DESKTOP="KDE"), patch(
                "fjader.core.shutil.which", return_value="/usr/bin/kbuildsycoca6"), patch(
                "fjader.core.subprocess.Popen") as spawn:
            core.sync_entries(force=True)
            spawn.assert_called_once_with(["/usr/bin/kbuildsycoca6", "--noincremental"],
                                          start_new_session=True)

    def test_validation(self):
        for bad in ['javascript:1', 'file:///etc/', 'https://a\nExec=ls', '--help',
                    'https://a:b@c/', 'https://a:100000', 'https://a\\b']:
            with self.assertRaises(ValueError):
                core.url(bad)
        for kwargs in [dict(id='../file'), dict(profile='..'), dict(name='a\nExec=ls'), dict(height=10)]:
            with self.assertRaises(ValueError):
                replace(self.a, **kwargs)

    def test_invalid_shared_profile(self):
        from dataclasses import asdict
        core.save(self.a)
        sibling = replace(self.a, id=core.new_id())
        path = core.APPS / (sibling.id + ".json")
        core.write(path, json.dumps(dict(asdict(sibling), width="bad")))
        with self.assertRaises(ValueError):
            core.save(replace(self.a, keep=False), b"must not be written")
        self.assertFalse(self.a.icon.exists())
        self.assertEqual(core.load(self.a.id), self.a)
        with self.assertRaises(ValueError):
            core.save(replace(self.a, id=core.new_id(), keep=False))
        with self.assertRaises(ValueError):
            wolf.remove(self.a, True)
        core.save(replace(self.a, keep=False, profile=core.new_id()))
        self.assertFalse(core.load(self.a.id).keep)

    def test_unreadable_profile_membership(self):
        core.save(self.a)
        core.write(core.APPS / (core.new_id() + ".json"), "{")
        with self.assertRaises(ValueError):
            core.save(replace(self.a, keep=False))
        with self.assertLogs("fjader.core", level="WARNING"):
            core.save(replace(self.a, name="Renamed"))
        self.assertEqual(core.load(self.a.id).name, "Renamed")

    def test_shared(self):
        a = self.a
        b = replace(a, id=core.new_id(), name="B")
        core.save(a)
        core.save(b)
        wolf.prepare(a)
        with self.assertRaises(ValueError):
            core.save(replace(b, keep=False))
        with self.assertRaises(ValueError):
            wolf.remove(a, True)
        wolf.remove(a, False)
        self.assertTrue(b.directory.exists())
        wolf.remove(b, True)
        self.assertFalse(a.directory.exists())

    def test_profile(self):
        a = replace(self.a, keep=True)
        wolf.prepare(a)
        self.assertIn('sanitizeOnShutdown", false', (a.directory/"user.js").read_text())
        self.assertIn("#nav-bar", (a.directory/"chrome/userChrome.css").read_text())
        wolf.prepare(a, True)
        self.assertIn('stylesheets", false', (a.directory/"user.js").read_text())
        self.assertEqual(wolf.command(a, True)[-1], "about:addons")
        self.assertEqual(wolf.command(a)[-1], a.address)
        self.assertIn(str(a.width), wolf.command(a))
        self.assertEqual(wolf.ublock(a), "Ej bekräftat")
        (a.directory/"extensions.json").write_text(json.dumps(
            {"addons":[{"id":"uBlock0@raymondhill.net", "active":True}]}))
        self.assertEqual(wolf.ublock(a), "Aktivt")

    def test_new_tab_shortcut(self):
        a = self.a
        wolf.prepare(a)
        keys = a.directory / "customKeys.json"
        cleared = {key: {} for key in (
            "key_newNavigatorTab", "key_newNavigatorTabContainer",
            "key_restoreLastClosedTabOrWindowOrSession", "key_newNavigator",
            "key_undoCloseWindow", "key_privatebrowsing")}
        self.assertEqual(json.loads(keys.read_text()), cleared)
        other = {"key": "x", "modifiers": "accel,shift"}
        keys.write_text(json.dumps({"other": other, "key_newNavigatorTab": {"key": "t"}}))
        wolf.prepare(a)
        self.assertEqual(json.loads(keys.read_text()), {"other": other, **cleared})
        keys.write_text("invalid")
        with self.assertRaises(ValueError):
            wolf.prepare(a)
        self.assertEqual(keys.read_text(), "invalid")

    def test_header(self):
        a = replace(self.a, name='App "A" & café')
        image = Image.new("RGBA", (16, 16), (255, 255, 255, 100))
        buf = BytesIO()
        image.save(buf, "PNG")
        core.save(a, buf.getvalue())
        # Existing app records from 1.0.3 have no header preference.
        path = core.APPS / (a.id + ".json")
        saved = json.loads(path.read_text())
        del saved["modern_header"]
        path.write_text(json.dumps(saved))
        self.assertTrue(core.load(a.id).modern_header)
        wolf.prepare(a)
        css = (a.directory/"chrome/userChrome.css").read_text()
        self.assertIn(json.dumps(a.name, ensure_ascii=False), css)
        self.assertIn("data:image/png;base64,", css)
        self.assertIn("--fjader-tile: #334155", css)
        self.assertIn('inTitlebar", 1', (a.directory/"user.js").read_text())
        wolf.prepare(replace(a, modern_header=False))
        self.assertIn('inTitlebar", 0', (a.directory/"user.js").read_text())
        wolf.prepare(a, addons=True)
        self.assertIn('inTitlebar", 0', (a.directory/"user.js").read_text())

    def test_icon(self):
        img = icons.convert(Path('se.fjader.Manager.svg').read_bytes(), True)
        self.assertEqual(Image.open(BytesIO(img)).size, (256, 256))
        core.save(self.a, icons.convert(img))
        self.assertTrue(self.a.icon.exists())
        core.save(self.a, b"")
        self.assertFalse(self.a.icon.exists())

    def test_dark_logos(self):
        def png(color, box, background=(0, 0, 0, 0)):
            image = Image.new("RGBA", (64, 64), background)
            image.paste(color, box)
            out = BytesIO()
            image.save(out, "PNG")
            return out.getvalue()
        dark = png((31, 35, 40, 255), (8, 8, 56, 56))
        tiled = icons.convert(dark)
        with Image.open(BytesIO(tiled)) as image:
            self.assertEqual(image.getpixel((image.width // 2, image.height // 2)), (31, 35, 40, 255))
            self.assertGreater(min(image.getpixel((image.width // 2, 2))), 200)
            self.assertEqual(image.getpixel((0, 0))[3], 0)
        # Converting twice must not add a second tile.
        self.assertEqual(icons.readable(tiled), tiled)
        for other in (png((30, 215, 96, 255), (8, 8, 56, 56)), png((0, 0, 255, 255), (8, 8, 56, 56)),
                      png((255,) * 4, (8, 8, 56, 56)),
                      png((255,) * 4, (24, 24, 40, 40), (0, 0, 0, 255)), png((0,) * 4, (0, 0, 64, 64))):
            self.assertEqual(icons.readable(other), other)
        # fjader --sync repairs logos that an older version saved.
        core.save(self.a, dark)
        core.sync_entries()
        self.assertEqual(self.a.icon.read_bytes(), dark)
        core.sync_entries(force=True)
        self.assertEqual(self.a.icon.read_bytes(), tiled)

    def test_fetch(self):
        calls = []
        def read(request, timeout):
            calls.append(request.full_url)
            if len(calls) == 1:
                return BytesIO(b'<link rel="icon" href="//other.test/icon"><link rel="icon" href="/local.png">')
            return BytesIO(icons.convert(Path('se.fjader.Manager.svg').read_bytes(), True))
        with patch("fjader.icons.build_opener") as opener:
            opener.return_value.open.side_effect = read
            icons.fetch(self.a.address)
        self.assertEqual(calls, ['https://example.org/', 'https://example.org/local.png'])

    def test_install(self):
        if not any(browsers.installed(b) for b in ("firefox", "librewolf")):
            self.skipTest("No native browser installed")
        env = dict(os.environ, XDG_DATA_HOME=str(core.BASE))
        subprocess.run(["./Installera", "--no-launch"], env=env, check=True)
        target = core.BASE/"fjader/program/fjader-app"
        subprocess.run([target, "--help"], env=env, check=True, stdout=subprocess.PIPE)
        self.assertTrue((target.parent/"fjader/glyphs/fjader-add-symbolic.svg").is_file())
        subprocess.run(["./Installera", "--remove"], env=env, check=True)
        self.assertFalse(target.exists())

    def test_palette_is_readable(self):
        def light(colour):
            parts = [int(colour[i:i+2], 16) / 255 for i in (1, 3, 5)]
            parts = [p / 12.92 if p <= .04045 else ((p + .055) / 1.055) ** 2.4 for p in parts]
            return sum(p * w for p, w in zip(parts, (.2126, .7152, .0722))) + .05
        for colours in (palette.DARK, palette.LIGHT):
            for front, backs in (("text", "page field bar card menu select"), ("link", "page field card menu"),
                                 ("danger", "page card"), ("on_accent", "accent")):
                for back in backs.split():
                    pair = sorted((light(colours[front]), light(colours[back])))
                    self.assertGreater(pair[1] / pair[0], 4.5, (front, back))

    def test_ui(self):
        try:
            from fjader import ui
        except (ImportError, ValueError) as exc:
            self.skipTest(str(exc))
        ui.Gtk.init()
        if not ui.Gdk.Display.get_default():
            self.skipTest("Kräver en grafisk session")
        ui.Adw.init()
        app = ui.Adw.Application(application_id="se.fjader.Test", flags=ui.Gio.ApplicationFlags.NON_UNIQUE)
        app.register(None)
        errors = []
        provider = ui.Gtk.CssProvider()
        provider.connect("parsing-error", lambda _, section, error: errors.append(error.message))
        provider.load_from_path(str(core.ROOT / "motion.css"))
        for dark in (True, False):
            provider.load_from_string(palette.css(dark))
        self.assertEqual(errors, [])
        ui.load_motion()
        # A misspelled icon would only show up as a placeholder.
        theme = ui.Gtk.IconTheme.get_for_display(ui.Gdk.Display.get_default())
        used = set(re.findall(r'"(fjader-\w+-symbolic)"', (core.ROOT / "ui.py").read_text(encoding="utf-8")))
        self.assertEqual(used, {path.stem for path in (core.ROOT / "glyphs").glob("*.svg")})
        self.assertEqual([name for name in used if not theme.has_icon(name)], [])
        manager = ui.Manager(app)
        manager.present()
        # A desktop theme may colour a focused button for a highlight it lacks.
        theme = ui.Gtk.CssProvider()
        theme.load_from_string("button:focus { color: #010203; }")
        display = ui.Gdk.Display.get_default()
        ui.Gtk.StyleContext.add_provider_for_display(display, theme, ui.Gtk.STYLE_PROVIDER_PRIORITY_USER)
        self.addCleanup(ui.Gtk.StyleContext.remove_provider_for_display, display, theme)
        # Outside the manager the imitation works, so the check below means something.
        plain = ui.Gtk.Button()
        menu = manager.menu.get_first_child()
        for item, themed in ((plain, True), (menu, False)):
            item.set_state_flags(ui.Gtk.StateFlags.FOCUSED, False)
            (self.assertEqual if themed else self.assertNotEqual)(item.get_color().to_string(), "rgb(1,2,3)")
            item.unset_state_flags(ui.Gtk.StateFlags.FOCUSED)
        from fjader import language
        self.enterContext(patch.object(language, "_active", None))
        manager.languages.set_selected(1)
        self.assertEqual(manager.search.get_placeholder_text(), "Sök på namn eller webbplats")
        manager.languages.set_selected(2)
        self.assertEqual(manager.search.get_placeholder_text(), "Search by name or website")
        editor = ui.Editor(manager)
        editor.present(manager)
        editor.name.set_text(self.a.name)
        editor.address.set_text(self.a.address)
        editor.address_switch.set_active(True)
        # The extension screen follows a new app. Never read the real browsers here.
        from test_extensions import addon, profile
        from fjader import extensions
        profile(core.BASE/"everyday/abc", addon("one@test", "One & <only>"))
        self.enterContext(patch.object(extensions, "roots", return_value=[("firefox", core.BASE/"everyday")]))
        with patch("fjader.browsers.installed", return_value=True), patch.object(ui, "Extensions", wraps=ui.Extensions) as shown:
            editor.save()
        shown.assert_called_once()
        self.assertEqual(core.apps()[0].name, self.a.name)
        screen = ui.Extensions(manager, core.apps()[0])
        screen.present(manager)
        screen.switches["one@test"].set_active(True)
        self.assertTrue(screen.save())
        self.assertTrue((core.apps()[0].directory/"extensions/one@test.xpi").is_file())
        self.assertTrue(ui.Extensions(manager, core.apps()[0]).switches["one@test"].get_active())
        self.assertTrue(core.apps()[0].show_address)
        # The dialogs are drawn once out of sight, and leave nothing behind.
        def rehearse():
            rehearsal = ui.Rehearsal(manager)
            ui.GLib.source_remove(rehearsal.timer)
            return rehearsal

        def finished(rehearsal):
            self.assertIsNone(manager.stack.get_child())
            self.assertFalse(manager.cover.has_css_class("rehearsing"))
            self.assertIsNone(rehearsal.stage)
        before = sorted(core.BASE.rglob("*"))
        with patch.object(manager, "get_visible_dialog", return_value=None):
            for apps in (core.apps(), []):
                with patch.object(core, "apps", return_value=apps):
                    rehearsal, pages = rehearse(), set()
                    for _ in range(40):
                        if not rehearsal.step():
                            break
                        pages.add(type(rehearsal.stage).__name__)
                        self.assertTrue(manager.cover.has_css_class("rehearsing"))
                    self.assertEqual((pages, rehearsal.pages, rehearsal.steps), ({"Echo", "Stage"}, [], []))
                    finished(rehearsal)
            # It waits for the mouse and keyboard.
            rehearsal = rehearse()
            rehearsal.touch()
            self.assertTrue(rehearsal.step())
            self.assertIsNone(rehearsal.stage)
            # A new language replaces the page halfway through.
            rehearsal.touched = 0
            rehearsal.step()
            manager.languages.set_selected(1)
            manager.languages.set_selected(2)
            self.assertFalse(rehearsal.step())
            finished(rehearsal)
        # A real dialog stops it.
        rehearsal = rehearse()
        with patch.object(manager, "get_visible_dialog", return_value=screen):
            self.assertFalse(rehearsal.step())
        finished(rehearsal)
        self.assertEqual(sorted(core.BASE.rglob("*")), before)
        # A finished entrance is not left behind for GTK to replay.
        manager.section.add_css_class("enter")
        manager.settle(manager.section)
        self.assertFalse(manager.section.has_css_class("enter"))
        # Regaining focus must not rebuild the list and restart its animations.
        section = manager.section
        manager.refresh()
        self.assertIs(manager.section, section)
        core.save(replace(core.apps()[0], width=900))
        manager.refresh()
        self.assertIsNot(manager.section, section)
        self.assertEqual(manager.shown, {core.apps()[0].id})
        # Drawing options for the manager must not reach the browsers it starts.
        self.assertNotIn("full-redraw", os.environ.get("GSK_DEBUG", ""))
        # A page that fits has nothing to scroll and leaves the wheel alone.
        page = ui.Scroller(child=ui.Gtk.Label(label="Fjäder"))
        self.assertFalse(page.glide(1))
        # Fetch reads the icon the browser already has before it uses the network.
        editor = ui.Editor(manager, core.apps()[0])
        with patch("fjader.icons.fetch", side_effect=ValueError) as fetch, patch.object(ui.threading, "Thread") as thread:
            editor.download()
            thread.call_args.kwargs["target"]()
        fetch.assert_called_once_with(self.a.address, core.apps()[0].directory)
        for name in ("new", "find", "export", "import", "updates"):
            self.assertIsNotNone(manager.lookup_action(name))
        ui.Editor(manager, core.apps()[0]).present(manager)
        manager.destroy()
