"""Pages and header controls for a module that is planned but not built.

They show no readings of any kind, and their Connect and Stop controls are disabled:
they mark where the module will go and how it is expected to connect.
"""

from PySide6.QtWidgets import QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .widgets import card, label

NOT_BUILT = "This module is not built yet."


class PlannedBar(QWidget):
    """The header controls of a planned module, shaped like the coarse-approach ones."""

    def __init__(self, module):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        row.addWidget(label(f"{module.device} · not connected", role="muted"))
        self.connect_button = QPushButton("Connect")
        self.connect_button.setProperty("role", "primary")
        self.connect_button.setMinimumWidth(104)
        self.connect_button.setEnabled(False)
        self.connect_button.setToolTip(f"{module.name} is not built yet.")
        row.addWidget(self.connect_button)
        self.stop_button = None
        if module.stop_label:
            self.stop_button = QPushButton(module.stop_label)
            self.stop_button.setEnabled(False)
            self.stop_button.setToolTip(f"{module.name} is not built yet.")
            row.addWidget(self.stop_button)


class PlaceholderPage(QWidget):
    def __init__(self, module):
        super().__init__()
        self.planned_items = list(module.planned)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        outer.addWidget(label(module.name, role="pagetitle"))
        summary = label(module.summary, role="muted")
        summary.setWordWrap(True)
        outer.addWidget(summary)

        frame, layout = card()
        self.status = label(NOT_BUILT, role="heading")
        layout.addWidget(self.status)
        note = label("Nothing on this page is connected to hardware, and it shows no measurements.")
        note.setWordWrap(True)
        layout.addWidget(note)
        outer.addWidget(frame)

        frame, layout = card()
        layout.addWidget(label("How it would connect", role="heading"))
        self.connection = label(module.connection)
        self.connection.setWordWrap(True)
        self.connection.setMinimumHeight(4 * self.connection.fontMetrics().lineSpacing())
        layout.addWidget(self.connection)
        outer.addWidget(frame)

        frame, layout = card()
        layout.addWidget(label("Planned for this module", role="heading"))
        for item in self.planned_items:
            layout.addWidget(label(f"•  {item}"))
        outer.addWidget(frame)
        outer.addStretch(1)
