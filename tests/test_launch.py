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
