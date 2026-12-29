"""Refresh public download links or assemble the source ZIP from a clean checkout."""
import argparse
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fjader import __version__


VERSION = r"\d+\.\d+\.\d+"
RELEASE_URL = re.compile(
    rf"https://github\.com/crowkie/fjader/releases/(?:tag|download)/v{VERSION}"
    r"""(?=/|[)"'#?\s]|$)(?:/[\w.-]+)?"""
)


def release_text(text, version):
    """Update project URLs, their labels and current installation commands."""
    def update_url(match):
        return re.sub(VERSION, version, match.group())

    text = RELEASE_URL.sub(update_url, text)
    text = re.sub(rf"(?<=\[Fjäder ){VERSION}(?=\]\(https://github\.com/crowkie/fjader/releases/)",
                  version, text)
    text = re.sub(rf"(?<=sudo pacman -U \./fjader-){VERSION}(?=-\d+-any\.pkg\.tar\.zst)",
                  version, text)
    return re.sub(rf'(<p class="eyebrow">[^\n]*?(?:&nbsp; |· )v){VERSION}(?=</p>)',
                  lambda match: match[1] + version, text)


def update_links():
    for name in ("README.md", "README.sv.md", "docs/index.html"):
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        updated = release_text(text, __version__)
        if updated != text:
            path.write_text(updated, encoding="utf-8")


def source_zip(destination):
    subprocess.run(["git", "diff", "--quiet", "HEAD"], cwd=ROOT, check=True)
    prefix = f"Fjader-{__version__}"
    files = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(destination / (prefix + ".zip"), "w", ZIP_DEFLATED) as archive:
        for name in filter(None, files):
            if name.startswith("android/"):
                continue  # The Android app has its own releases
            path = ROOT / name
            target = prefix + "/" + name
            if name.endswith(".cmd"):
                archive.writestr(target, path.read_text(encoding="utf-8").replace("\n", "\r\n"))
            else:
                archive.write(path, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--links", action="store_true")
    mode.add_argument("--zip", type=Path)
    args = parser.parse_args()
    if args.links:
        update_links()
    else:
        source_zip(args.zip)
