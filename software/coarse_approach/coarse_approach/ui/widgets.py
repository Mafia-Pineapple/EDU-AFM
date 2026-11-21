"""Small custom widgets: cards, limit badges, the travel bar, the jog dial and the position chart."""

from collections import deque
import time

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QAbstractButton, QFrame, QLabel, QSizePolicy, QToolTip, QVBoxLayout, QWidget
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


class ElidedLabel(QLabel):
    """A one-line label that shortens its text with an ellipsis when it is given less room than it wants."""

    def minimumSizeHint(self):
        return QSize(28, super().minimumSizeHint().height())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        text = self.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        painter.drawText(self.rect(), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), text)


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
    """Where the carriage is along its travel: the low end at the top, as the stage is mounted.

    Each end lights up when its limit switch is active. The marker is faint until both ends are measured.
    """

    def __init__(self):
        super().__init__()
        self.setFixedWidth(18)
        self.setMinimumHeight(120)
        self.fraction = None
        self.estimated = True
        self.low = self.high = False
        self.low_name, self.high_name = "low", "high"

    def set_ends(self, low_name, high_name):
        self.low_name, self.high_name = low_name, high_name
        self.setToolTip(f"Travel: {low_name} at the top, {high_name} at the bottom")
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
        palette = theme.current
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        centre = self.width() / 2
        track = QRectF(centre - 3, 9, 6, self.height() - 18)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(palette["raised"]))
        painter.drawRoundedRect(track, 3, 3)
        for active, y in ((self.low, track.top()), (self.high, track.bottom())):
            painter.setBrush(QColor(palette["warn_bg"] if active else palette["border"]))
            painter.drawRoundedRect(QRectF(centre - 8, y - 3, 16, 6), 3, 3)
        if self.fraction is not None:
            colour = QColor(palette["accent"])
            if self.estimated:
                colour.setAlpha(110)
            painter.setBrush(colour)
            painter.drawEllipse(QPointF(centre, track.top() + self.fraction * track.height()), 7, 7)


class DialRegion:
    """One clickable region of the jog dial. It answers like a button, so the page treats it as one."""

    def __init__(self, dial, command):
        self.dial, self.command = dial, command
        self.label = self.tip = ""
        self.enabled = self.visible = True

    def text(self):
        return self.label

    def setText(self, text):
        self.label = text
        self.dial.update()

    def toolTip(self):
        return self.tip

    def setToolTip(self, tip):
        self.tip = tip

    def isEnabled(self):
        return self.enabled and self.dial.isEnabled()

    def setEnabled(self, enabled):
        self.enabled = bool(enabled)
        self.dial.update()

    def isVisible(self):
        return self.visible

    def setVisible(self, visible):
        self.visible = bool(visible)
        self.dial.update()

    def click(self):
        if self.visible and self.isEnabled():
            self.command()


class JogDial(QWidget):
    """A round jog pad for one axis.

    The top half jogs toward the low end and the bottom half toward the high end, as the stage is mounted.
    Each half is split into concentric bands: the smallest step nearest the centre, the largest on the rim.
    The hub is Home.
    """

    jog_clicked = Signal(int, int)      # sign, step index
    home_clicked = Signal()

    STEPS = 4
    LARGEST = 440       # the dial stops growing here, so it never dwarfs the readout above it
    GAP = 3

    def __init__(self):
        super().__init__()
        self.setMinimumSize(230, 230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.home = DialRegion(self, self.home_clicked.emit)
        self.home.label = "Home"
        self.jog = {(sign, index): DialRegion(self, lambda sign=sign, index=index: self.jog_clicked.emit(sign, index))
                    for sign in (-1, 1) for index in range(self.STEPS)}
        self.hovered = self.pressed = None

    def regions(self):
        """Every region as (region, outline, label centre, band width), in widget coordinates."""
        radius = min(self.width(), self.height(), self.LARGEST) / 2 - 1
        centre = QPointF(self.width() / 2, self.height() / 2)
        hub = radius * 0.34
        band = (radius - hub) / self.STEPS
        found = []
        for sign in (-1, 1):
            half = QPainterPath()
            top = centre.y() - radius - 1 if sign < 0 else centre.y() + self.GAP / 2
            half.addRect(QRectF(centre.x() - radius - 1, top, 2 * radius + 2, radius + 1 - self.GAP / 2))
            for index in range(self.STEPS):
                inner, outer = hub + index * band + self.GAP, hub + (index + 1) * band
                ring, hole = QPainterPath(), QPainterPath()
                ring.addEllipse(centre, outer, outer)
                hole.addEllipse(centre, inner, inner)
                outline = ring.subtracted(hole).intersected(half)
                middle = QPointF(centre.x(), centre.y() + sign * (inner + outer) / 2)
                found.append((self.jog[sign, index], outline, middle, outer - inner))
        outline = QPainterPath()
        outline.addEllipse(centre, hub, hub)
        found.append((self.home, outline, centre, hub))
        return found

    def region_at(self, position):
        for region, outline, _, _ in self.regions():
            if region.visible and outline.contains(QPointF(position)):
                return region
        return None

    def paintEvent(self, event):
        palette = theme.current
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for region, outline, middle, width in self.regions():
            if not region.visible:
                continue
            active = region.isEnabled()
            hot = active and region is self.hovered
            down = hot and region is self.pressed
            if not active:
                fill, edge, ink = palette["surface"], palette["border"], palette["muted"]
            elif region is self.home:
                fill = palette["fill_hover"] if hot else palette["fill"]
                edge, ink = fill, palette["on_fill"]
            else:
                fill = palette["selection"] if down else palette["raised"]
                edge = palette["accent"] if hot else palette["border"]
                ink = palette["text"]
            painter.setPen(QPen(QColor(edge), 1.5 if hot else 1))
            painter.setBrush(QColor(fill))
            painter.drawPath(outline)
            if region is self.home:
                self.draw_house(painter, middle, width * 0.42, QColor(ink))
                continue
            font = QFont(theme.FONT_FAMILY)
            font.setBold(True)
            font.setPixelSize(round(max(11, min(16, width * 0.55))))
            painter.setFont(font)
            painter.setPen(QColor(ink))
            box = QRectF(0, 0, self.width(), width)
            box.moveCenter(middle)
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, region.label)

    @staticmethod
    def draw_house(painter, centre, size, colour):
        """The Home symbol: a solid house with a doorway, `size` from its centre to the tip of the roof."""
        house = QPainterPath()
        house.moveTo(-size, -0.05 * size)
        house.lineTo(0, -size)
        house.lineTo(size, -0.05 * size)
        house.lineTo(0.7 * size, -0.05 * size)
        house.lineTo(0.7 * size, 0.85 * size)
        house.lineTo(-0.7 * size, 0.85 * size)
        house.lineTo(-0.7 * size, -0.05 * size)
        house.closeSubpath()
        door = QPainterPath()
        door.addRect(QRectF(-0.2 * size, 0.3 * size, 0.4 * size, 0.6 * size))
        pen = QPen(colour, size * 0.14)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(colour)
        painter.drawPath(house.subtracted(door).translated(centre.x(), centre.y() - 0.05 * size))

    def event(self, event):
        if event.type() == QEvent.Type.ToolTip:
            region = self.region_at(event.pos())
            if region and region.tip:
                QToolTip.showText(event.globalPos(), region.tip, self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    def mouseMoveEvent(self, event):
        region = self.region_at(event.position())
        if region is not self.hovered:
            self.hovered = region
            self.update()

    def leaveEvent(self, event):
        self.hovered = None
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.hovered = self.pressed = self.region_at(event.position())
            self.update()

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pressed, self.pressed = self.pressed, None
        self.hovered = self.region_at(event.position())
        self.update()
        if pressed is not None and pressed is self.hovered:
            pressed.click()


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
