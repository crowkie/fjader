import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fjader import core, wolf


class Launch(unittest.TestCase):
    def test_require_ubo(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = core.App(core.new_id(), 'Demo', 'https://example.org', core.new_id(), require_ubo=True)
            with patch.multiple(core, BASE=Path(tmp), APPS=Path(tmp)/'apps',
                                MENU=Path(tmp)/'menu', PROFILES=Path(tmp)/'profiles'), \
                    patch("fjader.wolf.subprocess.Popen") as popen:
                popen.return_value.pid = os.getpid()
                core.save(a)
                self.assertTrue(wolf.launch(a.id)[1])
                self.assertEqual(popen.call_args.args[0][-1], "about:addons")
                self.assertNotIn(a.address, popen.call_args.args[0])
                with patch("fjader.wolf.ublock", return_value="Aktivt"):
                    self.assertFalse(wolf.launch(a.id)[1])
                self.assertEqual(popen.call_args.args[0][-1], a.address)
                self.assertEqual(popen.call_args.kwargs["env"]["MOZ_APP_REMOTINGNAME"], a.key)

    def test_optional_extension_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = core.App(core.new_id(), 'Demo', 'https://example.org', core.new_id())
            with patch.multiple(core, BASE=Path(tmp), APPS=Path(tmp)/'apps',
                                MENU=Path(tmp)/'menu', PROFILES=Path(tmp)/'profiles'), patch("fjader.wolf.subprocess.Popen") as popen:
                popen.return_value.pid = os.getpid()
                core.save(a)
                self.assertTrue(a.keep)
                for status in ("Aktivt", "Ej bekräftat", "Inaktiverat"):
                    with patch("fjader.wolf.ublock", return_value=status):
                        self.assertFalse(wolf.launch(a.id)[1])
                        self.assertEqual(popen.call_args.args[0][-1], a.address)
                prefs = (a.directory/"user.js").read_text()
                self.assertIn('places.history.enabled", true', prefs)
                self.assertIn('cookiesAndStorage", false', prefs)
                self.assertIn('browser.translations.automaticallyPopup", false', prefs)
                self.assertIn('privacy.resistFingerprinting", false', prefs)
                self.assertIn('privacy.spoof_english", 1', prefs)
                self.assertIn('couldRestoreSession.count", -1', prefs)

    def test_blank_diagnostic_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = core.App(core.new_id(), 'Demo', 'https://example.org', core.new_id())
            with patch.multiple(core, BASE=Path(tmp), APPS=Path(tmp)/'apps',
                                MENU=Path(tmp)/'menu', PROFILES=Path(tmp)/'profiles'), patch("fjader.wolf.subprocess.Popen") as popen:
                popen.return_value.pid = os.getpid()
                core.save(a)
                wolf.launch(a.id, diagnostic_blank=True)
                self.assertEqual(popen.call_args.args[0][-1], "about:blank")
                self.assertIn(str(a.directory), popen.call_args.args[0])
                self.assertEqual(core.load(a.id), a)
                wolf.launch(a.id)
                self.assertEqual(popen.call_args.args[0][-1], a.address)
