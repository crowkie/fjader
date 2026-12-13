"""Run from the checkout root with x64 Python 3.13 and the MSVC tools on PATH."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fjader import __version__

Path("version.nsh").write_text(f'!define VERSION "{__version__}"\n')
out = Path("runtime")
out.mkdir()
archive = Path("python.zip")
urllib.request.urlretrieve("https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip", archive)
if hashlib.sha256(archive.read_bytes()).hexdigest() != "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38":
    raise ValueError("Python archive checksum mismatch")
with zipfile.ZipFile(archive) as z:
    z.extractall(out)

subprocess.run([sys.executable, "-m", "pip", "install", "--no-compile", "--only-binary=:all:",
                "--target", str(out), "--require-hashes", "-r", "requirements-portable.txt"], check=True)
(out / "python313._pth").write_text("python313.zip\n.\nwin32\nwin32/lib\npythonwin\npywin32_system32\n")
for dll in (out / "pywin32_system32").glob("*.dll"):
    shutil.copy(dll, out)
for name in ["LICENSE", "se.fjader.Manager.ico", "se.fjader.Manager.svg", "packaging/LGPL-3",
             "packaging/GPL-3", "packaging/ThirdParty.txt"]:
    shutil.copy(name, out)
shutil.copytree("fjader", out / "fjader", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy("fjader-app", out / "fjader_desktop.py")
(out / "Starttest-Windows.cmd").write_text('@echo off\n"%~dp0python.exe" -B -X utf8 -m fjader.starttest\npause\n')
subprocess.run(["rc", "/fo", "icon.res", "packaging/icon.rc"], check=True)
subprocess.run(["cl", "/utf-8", "/O2", "/MT", "packaging/main.c", "icon.res", "shell32.lib",
                "user32.lib", str(Path(sys.base_prefix)/"libs/python313.lib"), "/link",
                "/SUBSYSTEM:WINDOWS", "/OUT:runtime/Fjader.exe"], check=True)

with open("remove.nsh", "w", encoding="utf-8-sig") as file:
    for path in sorted(out.rglob("*"), reverse=True):
        name = str(path.relative_to(out)).replace("$", "$$")
        print(("RMDir" if path.is_dir() else "Delete") + ' "$INSTDIR\\' + name + '"', file=file)
