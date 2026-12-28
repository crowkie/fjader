"""Collect everything the Windows installer needs in one folder.

Run from the checkout root with x64 Python 3.15 and the MSVC tools on PATH.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fjader import __version__

PYTHON = ("https://www.python.org/ftp/python/3.15.3/python-3.15.3-embed-amd64.zip",
          "7a81e95e5d28752c0a22b3eb6511738ce22749c78d58785bcd41678477b1be50")
GTK = ("https://github.com/wingtk/gvsbuild/releases/download/2026.12.0/GTK4_Gvsbuild_2026.12.0_x64.zip",
       "f79c14dd320d1afd62baf2652d62ee96a589a418b43ed4f3772c70fc9df92610")
# GTK loads these by name. The libraries that they need in turn are found below.
LIBRARIES = ["gtk-4-1.dll", "adwaita-1-0.dll", "rsvg-2-2.dll", "girepository-2.0-0.dll", "cairo-2.dll",
             "cairo-gobject-2.dll", "pangocairo-1.0-0.dll", "gmodule-2.0-0.dll", "graphene-1.0-0.dll",
             "gdk_pixbuf-2.0-0.dll", "harfbuzz-gobject.dll", "gthread-2.0-0.dll", "gspawn-win64-helper.exe",
             "gspawn-win64-helper-console.exe"]
TYPELIBS = ["Adw-1", "cairo-1.0", "freetype2-2.0", "Gdk-4.0", "GdkPixbuf-2.0", "GdkWin32-4.0", "Gio-2.0",
            "GioWin32-2.0", "GLib-2.0", "GLibWin32-2.0", "GModule-2.0", "GObject-2.0", "Graphene-1.0", "Gsk-4.0",
            "Gtk-4.0", "HarfBuzz-0.0", "Pango-1.0", "PangoCairo-1.0", "Rsvg-2.0", "win32-1.0"]

out = Path("runtime")
out.mkdir()


def download(source, name):
    url, checksum = source
    path = Path(name)
    urllib.request.urlretrieve(url, path)
    with path.open("rb") as file:
        if hashlib.file_digest(file, "sha256").hexdigest() != checksum:
            raise ValueError(f"{name}: checksum mismatch")
    return path


def imports(path):
    text = subprocess.run(["dumpbin", "/nologo", "/dependents", str(path)], check=True,
                          capture_output=True, text=True).stdout
    return re.findall(r"^\s{4}(\S+\.dll)\s*$", text, re.M | re.I)


def collect(gtk):
    """Copy the libraries that GTK uses, and fail if one would be missing."""
    have = {path.name.lower(): path for path in (gtk / "bin").iterdir()}
    redist = Path(os.environ["VCToolsRedistDir"]) / "x64"
    runtime = {path.name.lower(): path for path in redist.glob("Microsoft.VC*.CRT/*.dll")}
    system = Path(os.environ["SystemRoot"]) / "System32"
    waiting, done = [*LIBRARIES, *(str(path) for path in out.rglob("*.pyd"))], set()
    while waiting:
        name = waiting.pop()
        if name.lower() in done:
            continue
        done.add(name.lower())
        if Path(name).suffix == ".pyd":
            waiting += imports(name)
        elif name.lower() in have:
            shutil.copy(have[name.lower()], out)
            waiting += imports(have[name.lower()])
        elif (out / name).exists() or name.lower().startswith(("api-ms-", "ext-ms-")):
            pass
        elif name.lower() in runtime:
            shutil.copy(runtime[name.lower()], out)
        elif name.lower().startswith("vulkan"):
            raise FileNotFoundError(f"{name} only exists with some graphics drivers")
        elif not (system / name).exists() and not list(out.rglob(name)):
            raise FileNotFoundError(name)
    for name in TYPELIBS:
        target = out / "lib/girepository-1.0"
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy(gtk / f"lib/girepository-1.0/{name}.typelib", target)
    for folder in ("share/icons/Adwaita", "share/icons/hicolor", "share/glib-2.0/schemas", "share/doc"):
        shutil.copytree(gtk / folder, out / folder)
    for path in (gtk / "share/locale").glob("sv/LC_MESSAGES/*.mo"):
        if re.match(r"gtk40|libadwaita|glib20", path.name):
            target = out / path.relative_to(gtk)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, target)


Path("version.nsh").write_text(f'!define VERSION "{__version__}"\n')
with zipfile.ZipFile(download(PYTHON, "python.zip")) as archive:
    archive.extractall(out)
gtk = Path("gtk")
with zipfile.ZipFile(download(GTK, "gtk.zip")) as archive:
    archive.extractall(gtk, [name for name in archive.namelist() if not name.endswith((".pdb", ".lib"))])

pip = [sys.executable, "-m", "pip", "install", "--no-compile", "--target", str(out)]
subprocess.run([*pip, "--only-binary=:all:", "--require-hashes", "-r", "requirements-windows.txt"], check=True)
subprocess.run([*pip, "--no-deps", "--no-index", *map(str, (gtk / "wheels").glob("*.whl"))], check=True)
(out / "python315._pth").write_text("python315.zip\n.\nwin32\nwin32/lib\npythonwin\npywin32_system32\n")
for dll in (out / "pywin32_system32").glob("*.dll"):
    shutil.copy(dll, out)
collect(gtk)
for name in ["LICENSE", "se.fjader.Manager.ico", "se.fjader.Manager.svg", "packaging/LGPL-3",
             "packaging/GPL-3", "packaging/ThirdParty.txt"]:
    shutil.copy(name, out)
shutil.copytree("fjader", out / "fjader", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copy("fjader-app", out / "fjader_desktop.py")
(out / "Starttest-Windows.cmd").write_text('@echo off\n"%~dp0python.exe" -B -X utf8 -m fjader.starttest\npause\n')
subprocess.run(["rc", "/fo", "icon.res", "packaging/icon.rc"], check=True)
subprocess.run(["cl", "/utf-8", "/O2", "/MT", "packaging/main.c", "icon.res", "shell32.lib",
                "user32.lib", str(Path(sys.base_prefix)/"libs/python315.lib"), "/link",
                "/SUBSYSTEM:WINDOWS", "/OUT:runtime/Fjader.exe"], check=True)

with open("remove.nsh", "w", encoding="utf-8-sig") as file:
    for path in sorted(out.rglob("*"), reverse=True):
        name = str(path.relative_to(out)).replace("$", "$$")
        print(("RMDir" if path.is_dir() else "Delete") + ' "$INSTDIR\\' + name + '"', file=file)
sizes = sorted(((path.stat().st_size, path.name) for path in out.rglob("*") if path.is_file()), reverse=True)
print(f"{sum(size for size, _ in sizes) / 1e6:.0f} MB in {len(sizes)} files. Largest:",
      ", ".join(f"{name} {size / 1e6:.0f}" for size, name in sizes[:12]))
