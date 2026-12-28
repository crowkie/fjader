"""Material 3 inspired motion for the Qt manager. Style sheets cannot animate."""
import sys
from PySide6.QtCore import QEasingCurve, QEvent, QObject, QPointF, QRectF, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QPainter, QPainterPath, QRadialGradient
from PySide6.QtWidgets import QCheckBox, QGraphicsOpacityEffect, QPushButton

STEP = 35  # milliseconds between items that enter together


def enabled():
    """Follow the Windows setting for animation effects."""
    if sys.platform != "win32":
        return True
    import ctypes
    value = ctypes.c_int(1)
    SPI_GETCLIENTAREAANIMATION = 0x1042
    ok = ctypes.windll.user32.SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(value), 0)
    return not ok or bool(value.value)


def spring(overshoot=1.4):
    curve = QEasingCurve(QEasingCurve.Type.OutBack)
    curve.setOvershoot(overshoot)
    return curve


def animate(owner, update, start, end, duration, curve=QEasingCurve.Type.OutCubic, done=None):
    """Run update(value) until end. Jump straight there when motion is off."""
    if not enabled():
        update(end)
        if done:
            done()
        return None
    animation = QVariantAnimation(owner)
    animation.setStartValue(float(start))
    animation.setEndValue(float(end))
    animation.setDuration(duration)
    animation.setEasingCurve(curve)
    animation.valueChanged.connect(update)
    if done:
        animation.finished.connect(done)
    animation.start(QVariantAnimation.DeletionPolicy.DeleteWhenStopped)
    return animation


def enter(widget, index=0):
    """Fade a widget in while it slides up into its place."""
    if not enabled():
        return
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0)
    widget.setGraphicsEffect(effect)
    layout = widget.layout()
    margins = layout.contentsMargins() if layout else None

    def update(value):
        effect.setOpacity(value)
        if margins:
            shift = round((1 - value) * 12)
            layout.setContentsMargins(margins.left(), margins.top() + shift,
                                      margins.right(), margins.bottom() - min(shift, margins.bottom()))

    def begin():
        animate(widget, update, 0, 1, 380, QEasingCurve.Type.OutQuint,
                lambda: widget.setGraphicsEffect(None))
    # The widget is the timer's context, so nothing runs after it is deleted.
    QTimer.singleShot(min(index, 7) * STEP, widget, begin)


class Glide(QObject):
    """Move a list or page smoothly when a mouse wheel is turned."""
    def __init__(self, area):
        super().__init__(area)
        self.bar, self.goal, self.running = area.verticalScrollBar(), 0, None
        area.viewport().installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() != QEvent.Type.Wheel:
            return False
        steps = event.angleDelta().y() / 120
        # A touchpad reports pixels and already moves smoothly.
        if not event.pixelDelta().isNull() or not steps or event.modifiers() or not enabled():
            self.stop()
            return False
        if self.bar.maximum() <= self.bar.minimum():
            return False
        start = self.goal if self.running else self.bar.value()
        self.goal = min(self.bar.maximum(), max(self.bar.minimum(), start - steps * 90))
        self.stop()
        self.running = animate(self, lambda value: self.bar.setValue(round(value)), self.bar.value(),
                               self.goal, 280, QEasingCurve.Type.OutCubic, self.finished)
        return True

    def stop(self):
        running, self.running = self.running, None
        if running:
            running.finished.disconnect()
            running.stop()

    def finished(self):
        self.running = None


class Button(QPushButton):
    """A push button with a ripple that starts under the pointer."""
    RADIUS = 7

    def __init__(self, text=""):
        super().__init__(text)
        self.origin, self.center = QPointF(), QPointF()
        self.spread = self.strength = 0.0
        self.pressed.connect(self.ripple)
        self.released.connect(self.fade)

    def mousePressEvent(self, event):
        self.origin = event.position()
        super().mousePressEvent(event)
        self.origin = QPointF()

    def ripple(self):
        if not enabled():
            return
        # Keyboard presses have no pointer position. Start in the middle.
        self.center = self.origin if not self.origin.isNull() else QPointF(self.rect().center())
        self.strength = 1.0
        animate(self, self.set_spread, 0, 1, 420)

    def fade(self):
        if self.strength:
            animate(self, self.set_strength, self.strength, 0, 380)

    def set_spread(self, value):
        self.spread = value
        self.update()

    def set_strength(self, value):
        self.strength = value
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.strength <= 0:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        shape = QPainterPath()
        shape.addRoundedRect(QRectF(self.rect()), self.RADIUS, self.RADIUS)
        painter.setClipPath(shape)
        reach = max(1.0, (self.width() ** 2 + self.height() ** 2) ** .5 * self.spread)
        color = self.palette().buttonText().color()
        color.setAlphaF(.2 * self.strength)
        clear = QColor(color)
        clear.setAlphaF(0)
        glow = QRadialGradient(self.center, reach)
        glow.setColorAt(0, color)
        glow.setColorAt(.8, color)
        glow.setColorAt(1, clear)
        painter.fillRect(self.rect(), glow)
        painter.end()


class Switch(QCheckBox):
    """The thumb slides with a spring, grows when on and stretches under a press."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(48, 28)
        self.place, self.grip = 0.0, 0.0
        self.toggled.connect(self.slide)
        self.pressed.connect(lambda: animate(self, self.set_grip, self.grip, 1, 120))
        self.released.connect(lambda: animate(self, self.set_grip, self.grip, 0, 260))

    def slide(self, checked):
        # Settings are filled in before the editor opens. Only animate on screen.
        if self.isVisible():
            animate(self, self.set_place, self.place, checked, 320, spring())
        else:
            self.set_place(float(checked))

    def set_place(self, value):
        self.place = value
        self.update()

    def set_grip(self, value):
        self.grip = value
        self.update()

    def hitButton(self, pos):
        return self.rect().contains(pos)

    @staticmethod
    def mix(off, on, amount):
        amount = min(1.0, max(0.0, amount))
        a, b = QColor(off), QColor(on)
        return QColor.fromRgbF(*(x + (y - x) * amount for x, y in zip(a.getRgbF()[:3], b.getRgbF()[:3])))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(.48)
        p.setPen(QColor("#548e8e") if self.hasFocus() else Qt.PenStyle.NoPen)
        p.setBrush(self.mix("#808685", "#aed3ce", self.place))
        p.drawRoundedRect(2, 4, 44, 20, 10, 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self.mix("#eeeeee", "#243131", self.place))
        radius = 6 + 2 * min(1.0, max(0.0, self.place)) + self.grip
        x = 13 + 20 * self.place
        p.drawEllipse(QPointF(min(36.0, max(10.0, x)), 14), radius, radius)
        p.end()
