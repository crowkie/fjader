#!/usr/bin/env bash
set -euo pipefail
makepkg --clean --nocheck
pkg=fjader-1.3.1-1-any.pkg.tar.zst
out=Fjader-1.3.1-CachyOS-x86_64
echo "<RCC><qresource prefix='/'>
<file alias='icon.svg'>se.fjader.Manager.svg</file>
<file alias='package'>$pkg</file>
</qresource></RCC>" > installer.qrc
/usr/lib/qt6/rcc installer.qrc -o resources.cpp
g++ -std=c++20 -O2 -s -fPIC -pie packaging/cachyos/installer.cpp resources.cpp $(pkg-config --cflags --libs Qt6Widgets) -o "$out"
export QT_QPA_PLATFORM=offscreen
./"$out" --check
timeout 10 ./"$out" --test-ui
mkdir -p dist
cp "$out" "$pkg" dist/
