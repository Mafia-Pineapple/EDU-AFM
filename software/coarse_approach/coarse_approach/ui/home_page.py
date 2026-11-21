"""The Home overview: the 3D view of a scan, and the status of each component of the instrument."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from . import theme
from .modules import COARSE, PLANNED
from .scan_panel import ScanPanel
from .widgets import card, label

STEPS = (
    "Open Coarse approach, pick a mechanism and select Connect. The simulated stage needs no hardware.",
    "Select Home both ends to measure the travel.",
    "Jog, move to a target, or run a repeatability trial. Logs and trial files go to the data folder.",
)


class HomePage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.open_buttons = {}
        self.status_labels = {}
        self.status_chips = {}
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        # Left: the scan. It is what the whole instrument produces, so it lives on Home.
        self.scan_panel = ScanPanel()
        outer.addWidget(self.scan_panel, 3)

        # Right: one card per component, then how to get started.
        side = QVBoxLayout()
        side.setSpacing(12)
        outer.addLayout(side, 2)
        frame, layout = card(margins=(16, 12, 16, 12), spacing=2)
        layout.addWidget(label("Instrument status", role="heading"))
        self.summary = label("", role="muted")
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        side.addWidget(frame)

        modules = (COARSE, *PLANNED)
        for module in modules:
            frame, layout = card(margins=(16, 10, 12, 10), spacing=4)
            frame.setToolTip(module.summary)
            head = QHBoxLayout()
            head.setSpacing(8)
            head.addWidget(label(module.name, role="heading"))
            chip = label("", role="chip")
            head.addWidget(chip)
            self.status_chips[module.key] = chip
            if module is COARSE:
                self.simulated_chip = label("SIMULATED", role="chip")
                self.simulated_chip.setProperty("state", "warn")
                head.addWidget(self.simulated_chip)
            head.addStretch(1)
            button = QPushButton("Open" if module.built else "Planned")
            button.setProperty("role", "quiet")
            button.setFixedWidth(78)
            button.setToolTip(f"Open {module.name}" if module.built else f"See what is planned for {module.name}")
            button.clicked.connect(lambda _=False, key=module.key: window.select_module(key))
            head.addWidget(button)
            self.open_buttons[module.key] = button
            layout.addLayout(head)
            status = label("", role="muted")
            # A wrapped label under-reports its height, so it is given room for two lines.
            status.setWordWrap(True)
            status.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
            status.setMinimumHeight(2 * status.fontMetrics().lineSpacing() + 4)
            layout.addWidget(status)
            self.status_labels[module.key] = status
            side.addWidget(frame)
            if not module.built:
                self.show_chip(chip, "off", "NOT BUILT")
                status.setText(f"Planned. {module.device}: not connected, nothing to show yet.")
        self.total = len(modules)

        frame, layout = card(margins=(16, 12, 16, 12), spacing=6)
        layout.addWidget(label("Getting started", role="heading"))
        for number, text in enumerate(STEPS, start=1):
            step = label(f"{number}.  {text}")
            step.setWordWrap(True)
            layout.addWidget(step)
        side.addWidget(frame)
        side.addStretch(1)

    @staticmethod
    def show_chip(chip, state, text):
        if chip.text() != text or chip.property("state") != state:
            chip.setText(text)
            theme.restyle(chip, state=state)

    def update_status(self):
        window = self.window
        state, text, detail = window.coarse_status()
        self.show_chip(self.status_chips[COARSE.key], state, text)
        self.status_labels[COARSE.key].setText(detail)
        self.simulated_chip.setVisible(window.mechanism.description.simulated)
        ready = 1 if text == "READY" else 0
        self.summary.setText(f"{ready} of {self.total} components ready. "
                             f"{len(PLANNED)} are planned and not built yet.")
