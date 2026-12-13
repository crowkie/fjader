import ast
import os
from pathlib import Path
from string import Formatter
import tempfile
import unittest
from unittest.mock import patch

from fjader import core, language


class Languages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(core, "BASE", Path(tmp.name)))
        self.enterContext(patch.object(language, "_active", None))

    def test_default_and_override(self):
        for system in ("sv", "sv_SE.UTF-8", "sv-FI", "sv_SE:en", "Swedish_Sweden"):
            self.assertEqual(language.resolve("system", system), "sv")
        for system in ("en_US", "fr_FR", "C", "", "de:sv", None):
            self.assertEqual(language.resolve("system", system), "en")
        self.assertEqual(language.resolve("sv", "de"), "sv")
        self.assertEqual(language.resolve("en", "sv_SE"), "en")

    def test_saved_preference(self):
        with patch.object(language, "system_locale", return_value="sv-SE"):
            self.assertEqual(language.preference(), "system")
            self.assertEqual(language.tr("Save"), "Spara")
            language.select("en")
            language._active = None
            self.assertEqual(language.tr("Save"), "Save")
            language.select("system")
            self.assertEqual(language.tr("Save"), "Spara")
            core.write(core.BASE / "language.txt", "bad")
            self.assertEqual(language.preference(), "system")
            with self.assertRaises(ValueError):
                language.select("bad")

    def test_catalog(self):
        for path in Path("fjader").glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "tr":
                    self.assertIn(node.args[0].value, language.SV, path)
        fields = lambda text: [x[1] for x in Formatter().parse(text) if x[1]]
        for en, sv in language.SV.items():
            self.assertEqual(fields(en), fields(sv))
