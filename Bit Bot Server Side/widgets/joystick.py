"""
widgets/joystick.py

Rewritten from scratch. The previous version only started dragging if you
clicked the exact 40x40 knob rect (easy to miss), and snapped straight back
to center on release with no interpolation -- both read as "broken"/jerky
in practice.

This version:
  - starts dragging from anywhere inside the base circle, not just the knob
  - eases back to center over ~12 frames at 60fps instead of snapping,
    emitting moved() during the ease so the gait engine sees a smooth
    ramp-down instead of a step to zero
  - antialiased painting, active-color feedback while dragging
"""

import math
from PyQt5.QtCore import Qt, QPointF, QTimer, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush
from PyQt5.QtWidgets import QWidget


class Joystick(QWidget):
    # vx, vy each in [-1, 1] -- vx is forward(+)/back(-), vy is left(+)/right(-)
    moved = pyqtSignal(float, float)
    released = pyqtSignal()

    def __init__(self, parent=None, base_radius=55, knob_radius=20):
        super().__init__(parent)
        self._base_radius = base_radius
        self._knob_radius = knob_radius
        size = int((base_radius + knob_radius) * 2)
        self.setMinimumSize(size, size)
        self._knob = QPointF(0, 0)  # offset from center, in px
        self._dragging = False

        self._return_timer = QTimer(self)
        self._return_timer.setInterval(16)  # ~60fps
        self._return_timer.timeout.connect(self._animate_return)

    def _center(self) -> QPointF:
        return QPointF(self.width() / 2, self.height() / 2)

    def _clamp(self, p: QPointF) -> QPointF:
        dist = math.hypot(p.x(), p.y())
        if dist <= self._base_radius or dist == 0:
            return p
        scale = self._base_radius / dist
        return QPointF(p.x() * scale, p.y() * scale)

    def _emit_current(self):
        vx = max(-1.0, min(1.0, -self._knob.y() / self._base_radius))
        vy = max(-1.0, min(1.0, self._knob.x() / self._base_radius))
        self.moved.emit(vx, vy)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        center = self._center()

        painter.setPen(QPen(QColor(0, 0, 0, 60), 1.5))
        painter.setBrush(QBrush(QColor(0, 0, 0, 15)))
        painter.drawEllipse(center, self._base_radius, self._base_radius)

        knob_center = center + self._knob
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(55, 138, 221) if self._dragging else QColor(110, 110, 110)))
        painter.drawEllipse(knob_center, self._knob_radius, self._knob_radius)

    def mousePressEvent(self, ev):
        self._return_timer.stop()
        self._dragging = True
        self._knob = self._clamp(QPointF(ev.pos()) - self._center())
        self.update()
        self._emit_current()

    def mouseMoveEvent(self, ev):
        if not self._dragging:
            return
        self._knob = self._clamp(QPointF(ev.pos()) - self._center())
        self.update()
        self._emit_current()

    def mouseReleaseEvent(self, ev):
        if not self._dragging:
            return
        self._dragging = False
        self._return_timer.start()

    def _animate_return(self):
        self._knob = self._knob * 0.72
        if math.hypot(self._knob.x(), self._knob.y()) < 0.5:
            self._knob = QPointF(0, 0)
            self._return_timer.stop()
            self.update()
            self._emit_current()
            self.released.emit()
            return
        self.update()
        self._emit_current()