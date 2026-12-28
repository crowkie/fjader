pkgname=fjader
pkgver=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' "$startdir/fjader/__init__.py")
url="https://github.com/crowkie/fjader"
pkgrel=1
pkgdesc="GTK manager for standalone web apps with Firefox, LibreWolf or Zen"
arch=('any')
license=('MIT')
depends=('python' 'python-gobject' 'gtk4' 'libadwaita>=1.5' 'python-pillow' 'python-cairo' 'librsvg')
optdepends=('librewolf: native LibreWolf' 'firefox: native Firefox' 'zen-browser-bin: native Zen' 'flatpak: sandboxed browsers')

check() {
    cd "$startdir"
    python -B -m unittest discover -s tests
    desktop-file-validate se.fjader.Manager.desktop
}

checkdepends=('desktop-file-utils' 'python-pip')

package() {
    cd "$startdir"
    install -Dm755 fjader-app "$pkgdir/usr/lib/fjader/fjader-app"
    install -Dm644 -t "$pkgdir/usr/lib/fjader/fjader" fjader/*.py fjader/*.css
    install -Dm644 -t "$pkgdir/usr/lib/fjader/fjader/glyphs" fjader/glyphs/*.svg
    install -Dm644 -t "$pkgdir/usr/share/applications" se.fjader.Manager.desktop
    install -Dm644 -t "$pkgdir/usr/share/icons/hicolor/scalable/apps" se.fjader.Manager.svg
    install -Dm644 -t "$pkgdir/usr/share/licenses/fjader" LICENSE
    install -Dm644 -t "$pkgdir/usr/share/doc/fjader" README.md
    mkdir -p "$pkgdir/usr/bin"
    ln -s /usr/lib/fjader/fjader-app "$pkgdir/usr/bin/fjader"
}
