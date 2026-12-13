"""Exercise the actual Linux portable launcher without a network download."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

@unittest.skipIf(os.name == "nt", "Linux shell launcher")
class PortableLauncher(unittest.TestCase):
    def test_linux_install(self):
        with tempfile.TemporaryDirectory(prefix="Fjader test ") as temp:
            base = Path(temp)
            env = dict(os.environ, XDG_DATA_HOME=temp, XDG_CURRENT_DESKTOP="Test")
            # Substitute an existing Python runtime only for the dependency step.
            bootstrap = """
import setup_portable as setup
def create(self, directory):
    setup.PYTHON.parent.mkdir(parents=True)
    setup.PYTHON.symlink_to(setup.sys.executable)
setup.venv.EnvBuilder.create = create
run = setup.run
setup.run = lambda *args: None if 'pip' in args else run(*args)
setup.install()
"""
            subprocess.run([sys.executable, "-c", bootstrap], env=env, check=True, stdout=subprocess.PIPE)
            package = base / "fjader/portable/fjader"
            old = package / "obsolete.py"
            old.touch()
            subprocess.run([sys.executable, "-c", bootstrap], env=env, check=True, stdout=subprocess.PIPE)
            self.assertFalse(old.exists())
            manager = base / "applications/se.fjader.Manager.desktop"
            launcher = base / "fjader/portable/fjader-app"
            self.assertIn(str(launcher), manager.read_text())
            subprocess.run([launcher, "--sync"], env=env, check=True)
            subprocess.run(["sh", "install-bazzite.sh", "--remove"], env=env,
                           stdout=subprocess.PIPE, check=True)
            self.assertFalse(manager.exists())
            self.assertFalse(launcher.exists())
