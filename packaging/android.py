"""Point the public pages at an Android release. Usage: python packaging/android.py 0.2.0"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = r"\d+\.\d+\.\d+"


def android_text(text, version):
    """Update links to the Android app and the version named in their labels."""
    return re.sub(rf"(android-|Fjader-Android-|(?<=\[)(?:Fjäder for |Fjäder för )?Android ){VERSION}",
                  lambda match: match[1] + version, text)


if __name__ == "__main__":
    if not re.fullmatch(VERSION, sys.argv[1]):
        sys.exit("Write the version as 1.2.3")
    for name in ("README.md", "README.sv.md", "docs/index.html"):
        path = ROOT / name
        path.write_text(android_text(path.read_text(encoding="utf-8"), sys.argv[1]), encoding="utf-8")
