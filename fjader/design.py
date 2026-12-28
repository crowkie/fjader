"""Small Qt components shared by the portable manager and its editor."""
from PySide6.QtCore import Qt, QByteArray
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPalette, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QComboBox, QCheckBox, QHBoxLayout, QLabel, QPushButton,
                               QVBoxLayout, QWidget)

PATHS = {
    "add": "M5 12h14M12 5v14",
    "link": "M14 4h6v6M20 4l-10 10M10 5H5v14h14v-5",
    "edit": "M4 20l5-1L21 7l-4-4L5 15zM14 6l4 4M5 15l4 4",
    "extensions": "M12 2l8 3v6q0 7-8 11Q4 18 4 11V5zM8 8l8 8",
    "reset": "M3 12l6-7h12v14H9zM11 9l6 6M11 15l6-6",
    "menu": "M5 7h14M5 12h14M5 17h14",
    "search": "M16 10a6 6 0 1 1-12 0 6 6 0 1 1 12 0M15 15l6 6",
}


def icon(key, color):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[key]}" stroke="{color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>'
    pix = QPixmap(48, 48)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(QByteArray(svg.encode())).render(painter)
    painter.end()
    return QIcon(pix)


def dark_theme(app):
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    palette = app.palette()
    for role, color in (
        (QPalette.Window, "#202020"), (QPalette.Base, "#171717"),
        (QPalette.Button, "#303232"), (QPalette.Text, "#eeeeee"),
        (QPalette.ButtonText, "#eeeeee"), (QPalette.WindowText, "#eeeeee"),
        (QPalette.PlaceholderText, "#aaaead"), (QPalette.Highlight, "#b8d5d3"),
        (QPalette.HighlightedText, "#142322")):
        palette.setColor(role, QColor(color))
    app.setPalette(palette)


class Selector(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(self.palette().buttonText().color(), 1.5, Qt.SolidLine, Qt.RoundCap))
        x, y = self.width() - 15, self.height() // 2
        p.drawLine(x - 4, y - 2, x, y + 2)
        p.drawLine(x, y + 2, x + 4, y - 2)
        p.end()


def style(window):
    dark = window.palette().window().color().lightness() < 128
    bg, card, fg, muted, hover, edge, accent = (
        ("#202020", "#171717", "#eeeeee", "#aaaead", "#303232", "#494c4c", "#b8d5d3")
        if dark else ("#f3f4f4", "#ffffff", "#192222", "#556161", "#e7eded", "#c5cece", "#add8d3"))
    window.setStyleSheet(f"""
        QWidget {{color:{fg};font-size:13px}}
        #surface, #body, QScrollArea {{background:{bg};border:none}}
        #card, QListWidget {{background:{card};border:none;border-radius:10px}}
        QLabel, QCheckBox {{background:transparent}}
        #muted {{color:{muted};font-size:12px}}
        #heading {{font-weight:600;font-size:14px}}
        QPushButton, QComboBox, QSpinBox {{background:{hover};border:1px solid transparent;
            padding:6px 10px;border-radius:7px;min-height:18px}}
        QPushButton#tool, QPushButton#launch {{background:transparent;padding:3px}}
        QPushButton#launch {{text-align:left}}
        QPushButton:hover, QPushButton#tool:hover, QPushButton#launch:hover {{background:{edge}}}
        QPushButton#primary {{background:{accent};color:#142322;font-weight:600}}
        QPushButton#danger {{background:#ffb4aa;color:#361410;font-weight:600}}
        QPushButton:pressed, QPushButton#primary:hover, QPushButton#danger:hover {{border-color:#507f80}}
        QPushButton:disabled {{color:{muted}}}
        QLineEdit {{border:1px solid {edge};border-radius:7px;background:{card};padding:7px}}
        QLineEdit:focus, QPushButton:focus, QPushButton#launch:focus, QPushButton#tool:focus {{border:1px solid #729f9e}}
        QListWidget::item, QListWidget::item:selected {{background:transparent}}
        QComboBox {{padding-right:28px; min-width:106px}}
        QScrollBar:vertical {{background:transparent;width:9px;margin:2px}}
        QScrollBar::handle:vertical {{background:{edge};border-radius:3px;min-height:28px}}
        QScrollBar::handle:vertical:hover {{background:{muted}}}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{height:0px}}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{background:transparent}}
        QComboBox:hover {{background:{edge}}}
        QComboBox:focus {{border:1px solid #729f9e}}
        QComboBox::drop-down {{width:0px;border:none;background:transparent}}
        QComboBox::down-arrow {{image:none;width:0px;height:0px}}
        QComboBox QAbstractItemView {{background:{card};color:{fg};outline:none;
            border:1px solid {edge};padding:4px;selection-background-color:{hover};selection-color:{fg}}}
        QMenu {{background:{card};border:1px solid {edge};padding:4px}}
        QMenu::item {{padding:6px 18px;border-radius:5px}}
        QMenu::item:selected {{background:{hover}}}
        QComboBox QAbstractItemView::item {{min-height:28px;padding:2px 6px}}
    """)
    return fg


def tool(key, label, callback, color):
    w = QPushButton()
    w.setObjectName("tool")
    w.setIcon(icon(key, color))
    w.setAccessibleName(label)
    w.setToolTip(label)
    w.setFixedSize(32, 32)
    w.clicked.connect(lambda _: callback())
    return w


def label(text, role=""):
    w = QLabel()
    w.setTextFormat(Qt.PlainText)
    w.setText(text)
    w.setObjectName(role)
    w.setWordWrap(True)
    return w


def card(layout, title):
    layout.addSpacing(8)
    layout.addWidget(label(title, "heading"))
    w = QWidget()
    w.setObjectName("card")
    box = QVBoxLayout(w)
    box.setContentsMargins(15, 12, 15, 12)
    box.setSpacing(12)
    layout.addWidget(w)
    return box


def row(box, title, control, hint=None):
    line = QHBoxLayout()
    captions = QVBoxLayout()
    captions.setSpacing(3)
    captions.addWidget(label(title))
    if hint:
        captions.addWidget(label(hint, "muted"))
    line.addLayout(captions, 1)
    control.setAccessibleName(title)
    line.addWidget(control)
    box.addLayout(line)


class Switch(QCheckBox):
    def __init__(self):
        super().__init__()
        self.setFixedSize(48, 28)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(.48)
        p.setPen(QColor("#548e8e") if self.hasFocus() else Qt.NoPen)
        p.setBrush(QColor("#aed3ce" if self.isChecked() else "#808685"))
        p.drawRoundedRect(2, 4, 44, 20, 10, 10)
        p.setBrush(QColor("#243131" if self.isChecked() else "#eeeeee"))
        p.drawEllipse(25 if self.isChecked() else 5, 6, 16, 16)
        p.end()
