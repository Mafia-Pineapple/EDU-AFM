"""The sidebar: the modules, the most recent trial runs, and the state of each piece of hardware.

It is dark in both themes, like the top bar. The hardware strip is also used on its own in the
top bar while the sidebar is hidden, so the state of the instrument is never out of sight.
"""

import os

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .. import trials
from .modules import COARSE, HOME, PLANNED
from .paths import asset
from .widgets import Mark, label

WIDTH = 236
INK = "#c9c9cf"
STATE_COLOURS = {"good": "#14b85a", "warn": "#f2c14e", "bad": "#c93a40", "off": "#55555c"}
KIND_NAMES = {trials.SAME_DIRECTION: "Same direction", trials.REVERSAL: "Reversal"}
NO_RUNS = "No trial runs saved yet."


def glyph(key):
    """A line drawing for a module or control, on a 20 by 20 grid."""
    path = QPainterPath()
    if key == "home":
        path.moveTo(3, 10); path.lineTo(10, 3.5); path.lineTo(17, 10)
        path.moveTo(5.5, 9); path.lineTo(5.5, 16.5); path.lineTo(14.5, 16.5); path.lineTo(14.5, 9)
    elif key == "coarse":           # a tip coming down onto a surface
        path.moveTo(10, 2.5); path.lineTo(10, 12.5)
        path.moveTo(6.2, 8.8); path.lineTo(10, 12.6); path.lineTo(13.8, 8.8)
        path.moveTo(3.5, 16.5); path.lineTo(16.5, 16.5)
    elif key == "nanopositioner":   # a raster scan
        path.moveTo(4, 5); path.lineTo(16, 5); path.lineTo(16, 10); path.lineTo(4, 10)
        path.lineTo(4, 15); path.lineTo(16, 15)
    elif key == "demodulator":      # one cycle of a sine wave
        path.moveTo(2.5, 10); path.cubicTo(5, 1.5, 7.5, 1.5, 10, 10); path.cubicTo(12.5, 18.5, 15, 18.5, 17.5, 10)
    elif key == "cantilever":       # a beam fixed at one end, with a tip
        path.addRect(QRectF(2.5, 5, 4, 6))
        path.moveTo(6.5, 8); path.lineTo(17.5, 8)
        path.moveTo(14.5, 8); path.lineTo(15.8, 13.5); path.lineTo(17, 8)
    elif key == "settings":         # three sliders
        for y, x in ((5.5, 12.5), (10, 7), (14.5, 13.5)):
            path.moveTo(3.5, y); path.lineTo(16.5, y)
            path.addEllipse(QPointF(x, y), 1.8, 1.8)
    elif key == "sidebar":          # a window with a side panel
        path.addRoundedRect(QRectF(2.5, 3.5, 15, 13), 2, 2)
        path.moveTo(8, 3.5); path.lineTo(8, 16.5)
    return path


def draw_glyph(painter, key, rect, colour):
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.translate(rect.x(), rect.y())
    painter.scale(rect.width() / 20, rect.height() / 20)
    pen = QPen(QColor(colour), 1.7)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(glyph(key))
    painter.restore()


def glyph_icon(key, colour=INK, size=20):
    pixmap = QPixmap(size * 2, size * 2)
    pixmap.setDevicePixelRatio(2)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    draw_glyph(painter, key, QRectF(0, 0, size, size), colour)
    painter.end()
    return QIcon(pixmap)


class StatusTile(QAbstractButton):
    """One piece of hardware: its drawing, and a bar under it in the colour of its state."""

    def __init__(self, module):
        super().__init__()
        self.module = module
        self.state = "off"
        self.setFixedSize(42, 40)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.show_state("off", "NOT BUILT" if not module.built else "NOT CONNECTED")

    def show_state(self, state, text):
        self.state = state
        self.status_text = text
        self.setToolTip(f"{self.module.name}: {text.capitalize()}")
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.underMouse() or self.isDown():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#2a2a2f"))
            painter.drawRoundedRect(QRectF(self.rect()), 5, 5)
        draw_glyph(painter, self.module.key, QRectF((self.width() - 20) / 2, 6, 20, 20),
                   INK if self.module.built else "#85858e")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(STATE_COLOURS.get(self.state, STATE_COLOURS["off"])))
        painter.drawRoundedRect(QRectF((self.width() - 22) / 2, 32, 22, 3), 1.5, 1.5)

    def enterEvent(self, event):
        self.update()

    def leaveEvent(self, event):
        self.update()


class StateDot(QWidget):
    def __init__(self):
        super().__init__()
        self.state = "off"
        self.setFixedSize(10, 10)

    def show_state(self, state):
        self.state = state
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(STATE_COLOURS.get(self.state, STATE_COLOURS["off"])))
        painter.drawEllipse(QRectF(1, 1, 8, 8))


class HardwareStrip(QWidget):
    """The state of every module's hardware. `compact` leaves out the heading, for the top bar."""

    chosen = Signal(str)

    def __init__(self, compact=False):
        super().__init__()
        self.compact = compact
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(6)
        self.dot = StateDot()
        self.name = label("", name="hardwarename")
        self.state_label = label("", name="hardwarestate")
        if not compact:
            head = QHBoxLayout()
            head.setContentsMargins(4, 0, 4, 0)
            head.setSpacing(8)
            head.addWidget(self.dot)
            head.addWidget(self.name, 1)
            column.addLayout(head)
            self.state_label.setContentsMargins(22, 0, 4, 0)
            column.addWidget(self.state_label)
            column.setSpacing(2)
            column.addSpacing(4)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4 if compact else 0)
        self.tiles = {}
        for module in (COARSE, *PLANNED):
            tile = StatusTile(module)
            tile.clicked.connect(lambda _=False, key=module.key: self.chosen.emit(key))
            self.tiles[module.key] = tile
            if not compact:
                row.addStretch(1)
            row.addWidget(tile)
        if not compact:
            row.addStretch(1)
        column.addLayout(row)

    def show_coarse(self, name, state, text):
        """Show the coarse stage's state. The other modules are not built, so theirs never changes."""
        self.dot.show_state(state)
        self.name.setText(name)
        self.state_label.setText(text)
        self.tiles[COARSE.key].show_state(state, text)


class Sidebar(QFrame):
    module_chosen = Signal(str)
    settings_chosen = Signal()
    problem = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("sidebar")
        self.setFixedWidth(WIDTH)
        column = QVBoxLayout(self)
        column.setContentsMargins(10, 9, 10, 10)
        column.setSpacing(2)

        head = QHBoxLayout()
        head.setContentsMargins(2, 0, 0, 0)
        head.setSpacing(9)
        self.home_button = Mark(asset("icon.svg"), size=30)
        self.home_button.setToolTip("Home")
        self.home_button.clicked.connect(lambda: self.module_chosen.emit(HOME.key))
        head.addWidget(self.home_button)
        head.addWidget(label("EDU-AFM", name="appname"))
        head.addStretch(1)
        column.addLayout(head)
        column.addSpacing(10)

        self.home_tab = self.nav_button(HOME)
        column.addWidget(self.home_tab)
        self.tabs = {}
        for module in (COARSE, *PLANNED):
            tab = self.nav_button(module)
            column.addWidget(tab)
            self.tabs[module.key] = tab

        column.addSpacing(8)
        column.addWidget(self.rule())
        column.addSpacing(8)
        caption = QHBoxLayout()
        caption.setContentsMargins(13, 0, 0, 0)
        caption.addWidget(label("RECENT RUNS", role="sidecaption"))
        caption.addStretch(1)
        column.addLayout(caption)
        column.addSpacing(2)
        self.runs_box = QVBoxLayout()
        self.runs_box.setContentsMargins(0, 0, 0, 0)
        self.runs_box.setSpacing(0)
        column.addLayout(self.runs_box)
        self.run_buttons = []
        self.no_runs = label(NO_RUNS, role="sidenote")
        self.no_runs.setContentsMargins(13, 4, 0, 0)
        self.no_runs.setWordWrap(True)
        column.addWidget(self.no_runs)
        column.addStretch(1)

        column.addWidget(self.rule())
        column.addSpacing(9)
        self.hardware = HardwareStrip()
        self.hardware.chosen.connect(self.module_chosen)
        column.addWidget(self.hardware)
        column.addSpacing(6)
        column.addWidget(self.rule())
        column.addSpacing(4)
        self.settings_button = QPushButton("  Settings")
        self.settings_button.setProperty("role", "side")
        self.settings_button.setIcon(glyph_icon("settings"))
        self.settings_button.setIconSize(QSize(20, 20))
        self.settings_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.settings_button.setToolTip("App settings: theme and data folder")
        self.settings_button.clicked.connect(self.settings_chosen)
        column.addWidget(self.settings_button)

    @staticmethod
    def rule():
        line = QFrame()
        line.setObjectName("siderule")
        return line

    def nav_button(self, module):
        button = QPushButton(f"  {module.name}")
        button.setProperty("role", "side")
        button.setProperty("planned", "false" if module.built else "true")
        button.setIcon(glyph_icon(module.key, INK if module.built else "#85858e"))
        button.setIconSize(QSize(20, 20))
        button.setCheckable(True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setToolTip(module.summary if module.built else f"Planned, not built yet. {module.summary}")
        button.clicked.connect(lambda _=False, key=module.key: self.module_chosen.emit(key))
        return button

    def show_module(self, key):
        self.home_tab.setChecked(key == HOME.key)
        for tab_key, tab in self.tabs.items():
            tab.setChecked(tab_key == key)

    def show_runs(self, runs):
        """List saved trial runs, newest first. Selecting one opens its file."""
        for button in self.run_buttons:
            self.runs_box.removeWidget(button)
            button.deleteLater()
        self.run_buttons = []
        for run in runs:
            counted = (f"{run.trials} trials" if run.valid == run.trials
                       else f"{run.valid} of {run.trials} valid")
            started = run.when.astimezone().strftime("%d %b %H:%M").lstrip("0")
            button = QPushButton(f"{KIND_NAMES.get(run.kind, run.kind)} · {counted}\n{started} · {run.mechanism}")
            button.setProperty("role", "run")
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setToolTip(f"Open {run.path}")
            button.clicked.connect(lambda _=False, path=run.path: self.open_run(path))
            self.runs_box.addWidget(button)
            self.run_buttons.append(button)
        self.no_runs.setVisible(not runs)

    def open_run(self, path):
        try:
            os.startfile(path)
        except (OSError, AttributeError) as exc:
            self.problem.emit(f"Could not open {path}: {exc}")
