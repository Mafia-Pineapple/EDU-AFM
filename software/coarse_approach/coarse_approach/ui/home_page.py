"""The Home overview: the status of each component of the instrument, and how to get started."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from . import theme
from .modules import COARSE, PLANNED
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
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        outer.addWidget(label("Instrument status", role="pagetitle"))
        self.summary = label("", role="muted")
        outer.addWidget(self.summary)

        grid = QGridLayout()
        grid.setSpacing(12)
        modules = (COARSE, *PLANNED)
        for index, module in enumerate(modules):
            frame, layout = card()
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
            layout.addLayout(head)
            summary = label(module.summary)
            status = label("", role="muted")
            for text in (summary, status):
                # Wrapped labels under-report their height, so each is given room for two lines.
                text.setWordWrap(True)
                text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
                text.setMinimumHeight(2 * text.fontMetrics().lineSpacing() + 6)
                layout.addWidget(text)
            self.status_labels[module.key] = status
            button = QPushButton(f"Open {module.name}" if module.built else "See what is planned")
            button.setMinimumHeight(34)
            if module.built:
                button.setProperty("role", "primary")
            button.clicked.connect(lambda _=False, key=module.key: window.select_module(key))
            row = QHBoxLayout()
            row.addWidget(button)
            row.addStretch(1)
            layout.addLayout(row)
            self.open_buttons[module.key] = button
            grid.addWidget(frame, index // 2, index % 2)
            if not module.built:
                self.show_chip(chip, "off", "NOT BUILT")
                status.setText(f"Planned. {module.device}: not connected, nothing to show yet.")
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        outer.addLayout(grid)
        self.total = len(modules)

        frame, layout = card()
        layout.addWidget(label("Getting started", role="heading"))
        for number, text in enumerate(STEPS, start=1):
            step = label(f"{number}.  {text}")
            step.setWordWrap(True)
            layout.addWidget(step)
        outer.addWidget(frame)
        outer.addStretch(1)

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
