"""Small custom widgets: cards, limit badges, the travel bar and the position chart."""

from collections import deque
import time

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractButton, QFrame, QLabel, QVBoxLayout, QWidget
import pyqtgraph as pg

from ..mechanisms.base import Reference
from . import theme


def label(text="", role=None, name=None):
    widget = QLabel(text)
    if role:
        widget.setProperty("role", role)
    if name:
        widget.setObjectName(name)
    return widget


def card(name="card", margins=(18, 16, 18, 16), spacing=12):
    frame = QFrame()
    frame.setObjectName(name)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(*margins)
    layout.setSpacing(spacing)
    return frame, layout


class Badge(QLabel):
    """A limit-switch indicator."""

    def __init__(self, name):
        super().__init__()
        self.name = name
        self.setProperty("role", "badge")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumWidth(128)
        self.show_state(None)

    def show_state(self, active):
        state = "—" if active is None else "active" if active else "clear"
        self.setText(f"{self.name.capitalize()}  {state}")
        theme.restyle(self, active="true" if active else "false")


class Mark(QAbstractButton):
    """The app's mark, drawn from the same artwork as its icon. Clicking it goes Home."""

    def __init__(self, source, size=44):
        super().__init__()
        self.setFixedSize(size, size)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.renderer = QSvgRenderer(str(source))

    def paintEvent(self, event):
        if self.renderer.isValid():
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            inset = 0 if self.underMouse() or self.isDown() else 1
            self.renderer.render(painter, QRectF(inset, inset, self.width() - 2 * inset, self.height() - 2 * inset))

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()


class TravelBar(QWidget):
    """Where the carriage is along its travel, with each end lighting up at its switch."""

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(32)
        self.fraction = None
        self.estimated = True
        self.low = self.high = False
        self.low_name, self.high_name = "low", "high"

    def set_ends(self, low_name, high_name):
        self.low_name, self.high_name = low_name, high_name
        self.update()

    def show_reading(self, reading, travel_mm):
        if reading is None:
            self.fraction, self.low, self.high = None, False, False
        else:
            self.fraction = max(0.0, min(1.0, reading.mm / travel_mm)) if travel_mm else None
            self.estimated = reading.reference is not Reference.BOTH_ENDS
            self.low, self.high = reading.low_limit, reading.high_limit
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width, height = self.width(), self.height()
        track = QRectF(8, 6, width - 16, 8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#27494c"))
        painter.drawRoundedRect(track, 4, 4)
        warn, idle = QColor("#ffd286"), QColor("#5d8580")
        for active, x in ((self.low, track.left()), (self.high, track.right())):
            painter.setBrush(warn if active else idle)
            painter.drawRoundedRect(QRectF(x - 3, 2, 6, 16), 3, 3)
        if self.fraction is not None:
            x = track.left() + self.fraction * track.width()
            colour = QColor("#96ecd1")
            if self.estimated:
                colour.setAlpha(120)
            painter.setBrush(colour)
            painter.drawEllipse(QPointF(x, track.center().y()), 7, 7)
        painter.setPen(QColor("#7fa39c"))
        font = painter.font()
        font.setPointSizeF(7.5)
        painter.setFont(font)
        flags = Qt.AlignmentFlag.AlignBottom
        painter.drawText(QRectF(8, 0, width / 2, height), flags | Qt.AlignmentFlag.AlignLeft,
                         f"{self.low_name} · 0 mm")
        painter.drawText(QRectF(width / 2 - 8, 0, width / 2, height), flags | Qt.AlignmentFlag.AlignRight,
                         self.high_name)


class PositionChart(QWidget):
    """Position over the last few minutes. The low end is drawn at the top, as on the bench."""

    WINDOWS = (1, 5, 15)        # minutes the operator can choose between

    def __init__(self):
        super().__init__()
        pg.setConfigOptions(antialias=True)
        self.samples = deque()
        self.window_minutes = 5
        self.plot = pg.PlotWidget()
        self.plot.setMenuEnabled(False)
        self.plot.setMouseEnabled(x=False, y=False)
        self.plot.hideButtons()
        self.plot.invertY(True)
        self.plot.showGrid(x=True, y=True, alpha=0.15)
        self.plot.setMinimumHeight(84)
        self.curve = self.plot.plot([], [])
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot)
        self.set_window(self.window_minutes)

    @property
    def divisor(self):
        """Seconds per unit on the time axis: minutes for the longer windows."""
        return 60 if self.window_minutes > 1 else 1

    def set_window(self, minutes):
        self.window_minutes = minutes
        self.plot.setXRange(-minutes * 60 / self.divisor, 0, padding=0)
        self.restyle()
        self.redraw()

    def restyle(self):
        palette = theme.current
        self.plot.setBackground(palette["surface"])
        self.curve.setPen(pg.mkPen(palette["accent"], width=2))
        time_label = "minutes ago" if self.divisor == 60 else "seconds ago"
        for name, text in (("bottom", time_label), ("left", "nominal mm")):
            axis = self.plot.getAxis(name)
            axis.setPen(pg.mkPen(palette["border"]))
            axis.setTextPen(pg.mkPen(palette["muted"]))
            axis.setLabel(text, color=palette["muted"])

    def clear(self):
        self.samples.clear()
        self.curve.setData([], [])

    def add(self, mm):
        """Record a reading. Recording carries on while the chart is hidden."""
        now = time.monotonic()
        self.samples.append((now, mm))
        longest = max(self.WINDOWS) * 60
        while self.samples and now - self.samples[0][0] > longest:
            self.samples.popleft()
        if not self.isHidden():
            self.redraw()

    def redraw(self):
        if not self.samples:
            self.curve.setData([], [])
            return
        now = self.samples[-1][0]
        span = self.window_minutes * 60
        shown = [(stamp, value) for stamp, value in self.samples if now - stamp <= span]
        self.curve.setData([(stamp - now) / self.divisor for stamp, _ in shown], [value for _, value in shown])

    def showEvent(self, event):
        super().showEvent(event)
        self.redraw()
