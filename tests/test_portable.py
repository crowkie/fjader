import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fjader import core

@unittest.skipUnless(importlib.util.find_spec("PySide6"), "Portable Qt dependencies")
class PortableTests(unittest.TestCase):
    def test_editor(self):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from fjader import portable
        qt = portable.QApplication.instance() or portable.QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with patch.multiple(core, BASE=base, APPS=base/"apps", PROFILES=base/"profiles",
                                MENU=base/"menu"), patch("fjader.browsers.installed", return_value=True):
                window = portable.Manager()
                editor = portable.Editor(window)
                editor.name.setText("Example")
                editor.address.setText("https://example.org/")
                editor.engine.setCurrentIndex(editor.engine.findData("firefox"))
                editor.save()
                window.refresh()
                self.assertEqual(window.rows.count(), 1)
                self.assertEqual(core.apps()[0].browser, "firefox")
                window.close()
                qt.processEvents()
