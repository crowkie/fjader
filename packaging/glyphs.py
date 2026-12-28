"""Draw the manager's button icons into fjader/glyphs. Needs PySide6.

Every icon is a set of lines on an 18 pixel grid with the same width and round
ends. They are saved as filled outlines, because older GTK versions recolour
only the fill of a symbolic icon.
"""
from math import atan2, ceil, cos, hypot, pi, sin, sqrt, tan
from pathlib import Path
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainterPath, QPainterPathStroker, QTransform

WIDTH = 1.7
ICONS = {
    "add": "M9 3.5V14.5M3.5 9H14.5",
    "menu": "M3 5H15M3 9H15M3 13H10",
    "link": "M7.6 5.4H5.6A3.6 3.6 0 0 0 5.6 12.6H7.6M10.4 5.4H12.4A3.6 3.6 0 0 1 12.4 12.6H10.4M6.6 9H11.4",
    "download": "M9 2.9V10.9M5.6 7.7L9 11.1L12.4 7.7M3 12.3V13A2.2 2.2 0 0 0 5.2 15.2H12.8A2.2 2.2 0 0 0 15 13V12.3",
    "image": "M6.2 2.9H11.8A3.3 3.3 0 0 1 15.1 6.2V11.8A3.3 3.3 0 0 1 11.8 15.1H6.2A3.3 3.3 0 0 1 2.9 11.8V6.2"
             "A3.3 3.3 0 0 1 6.2 2.9ZM3.4 12.7L7.3 9.2L13.2 14.6M11.4 6.7V6.71",
    "reset": "M3.3 3.4V7H6.9M3.7 6.8A6 6 0 1 1 3.3 11",
    "edit": "M3 15L3.7 11.7L11.5 3.9A1.85 1.85 0 0 1 14.1 6.5L6.3 14.3ZM10 5.4L12.6 8",
    "extension": "M2.9 6.8A1.7 1.7 0 0 1 4.6 5.1H6A1.85 1.85 0 1 1 9.4 5.1H10.8A1.7 1.7 0 0 1 12.5 6.8V8.3"
                 "A1.85 1.85 0 1 1 12.5 11.7V13.3A1.7 1.7 0 0 1 10.8 15H4.6A1.7 1.7 0 0 1 2.9 13.3Z",
    "protected": "M9 2.6L14.4 4.6V8.6C14.4 12 12.2 14.4 9 15.5C5.8 14.4 3.6 12 3.6 8.6V4.6ZM6.6 9L8.3 10.7L11.5 7.4",
}
TURN = {"link": -45}


def arc(path, r, large, sweep, x, y):
    """Add an SVG arc of a circle as curves."""
    start = path.currentPosition()
    dx, dy = (start.x() - x) / 2, (start.y() - y) / 2
    half = hypot(dx, dy)
    r = max(r, half)
    k = sqrt(max(0, r*r - half*half)) / half * (-1 if large == sweep else 1)
    cx, cy = k*dy + (start.x() + x)/2, -k*dx + (start.y() + y)/2
    a, b = atan2(start.y() - cy, start.x() - cx), atan2(y - cy, x - cx)
    turn = (b - a) % (2*pi) if sweep else -((a - b) % (2*pi))
    steps = ceil(abs(turn) / (pi/2))
    part = turn / steps
    h = 4/3 * tan(part/4) * r
    for i in range(steps):
        p, q = a + i*part, a + (i+1)*part
        path.cubicTo(cx + r*cos(p) - h*sin(p), cy + r*sin(p) + h*cos(p),
                     cx + r*cos(q) + h*sin(q), cy + r*sin(q) - h*cos(q),
                     cx + r*cos(q), cy + r*sin(q))


def lines(data):
    path = QPainterPath()
    for command, values in re.findall(r"([MLHVACZ])([^MLHVACZ]*)", data):
        v = [float(n) for n in values.split()]
        now = path.currentPosition()
        if command == "M":
            path.moveTo(*v)
        elif command == "L":
            path.lineTo(*v)
        elif command == "H":
            path.lineTo(v[0], now.y())
        elif command == "V":
            path.lineTo(now.x(), v[0])
        elif command == "C":
            path.cubicTo(*v)
        elif command == "A":
            arc(path, v[0], v[3] == 1, v[4] == 1, v[5], v[6])
        else:
            path.closeSubpath()
    return path


def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".").replace("-0.00", "0")


def svg(name):
    path = lines(ICONS[name])
    if name in TURN:
        path = QTransform().translate(9, 9).rotate(TURN[name]).translate(-9, -9).map(path)
    stroker = QPainterPathStroker()
    stroker.setWidth(WIDTH)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    stroker.setCurveThreshold(0.02)
    outline = stroker.createStroke(path)
    outline.setFillRule(Qt.FillRule.WindingFill)
    outline = outline.simplified()
    out, i = [], 0
    while i < outline.elementCount():
        e = outline.elementAt(i)
        points = [e]
        if e.isCurveTo():
            points += [outline.elementAt(i+1), outline.elementAt(i+2)]
        letter = "M" if e.isMoveTo() else "C" if e.isCurveTo() else "L"
        out.append(letter + " ".join(f"{number(p.x)} {number(p.y)}" for p in points))
        i += len(points)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 18 18">'
            f'<path fill="#222" fill-rule="evenodd" d="{"".join(out)}"/></svg>\n')


if __name__ == "__main__":
    folder = Path(__file__).resolve().parents[1] / "fjader/glyphs"
    folder.mkdir(exist_ok=True)
    for name in ICONS:
        (folder / f"fjader-{name}-symbolic.svg").write_text(svg(name), encoding="utf-8")
