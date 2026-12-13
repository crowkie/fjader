"""Generate a standalone PKGBUILD from the downloaded GitHub commit archive."""
import argparse
import hashlib
from pathlib import Path
import re
import tarfile


def recipe(archive):
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    with tarfile.open(archive, "r:gz") as source:
        root = source.next().name.rstrip("/")
        if not re.fullmatch(r"fjader-[a-f0-9]{40}", root):
            raise ValueError("Expected the GitHub archive for a full commit SHA")
        version_file = source.extractfile(root + "/fjader/__init__.py").read().decode()
        version = re.search(r'^__version__ = "(\d+\.\d+\.\d+)"$', version_file, re.M)[1]
        template = source.extractfile(root + "/PKGBUILD").read().decode()
    commit = root.removeprefix("fjader-")
    template = re.sub(r"^pkgver=.*$", "pkgver=" + version, template, flags=re.M)
    inputs = (
        f'_commit={commit}\n'
        'source=("$pkgname-$_commit.tar.gz::$url/archive/$_commit.tar.gz")\n'
        f"sha256sums=('{digest}')\n"
    )
    template = template.replace("check() {", inputs + "\ncheck() {")
    return template.replace('cd "$startdir"', 'cd "$srcdir/$pkgname-$_commit"')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(recipe(parser.parse_args().archive), end="")
