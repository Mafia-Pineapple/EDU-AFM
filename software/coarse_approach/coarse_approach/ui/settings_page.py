"""Coarse approach settings: the jog steps of the selected mechanism.

App-wide settings (theme, data folder) are on Home's Settings page.
"""

from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from .widgets import card, label


class SettingsPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        frame, layout = card()
        layout.addWidget(label("Jog steps", role="heading"))
        self.steps_hint = label("", role="muted")
        layout.addWidget(self.steps_hint)
        row = QHBoxLayout()
        self.step_entries = []
        for index in range(4):
            entry = QLineEdit()
            entry.setFixedWidth(110)
            entry.setPlaceholderText(f"Step {index + 1}")
            row.addWidget(entry)
            self.step_entries.append(entry)
        self.save_steps_button = QPushButton("Save steps")
        self.save_steps_button.setProperty("role", "primary")
        self.save_steps_button.clicked.connect(self.save_steps)
        row.addWidget(self.save_steps_button)
        row.addStretch(1)
        layout.addLayout(row)
        self.scale_label = label("", role="muted")
        self.scale_label.setWordWrap(True)
        layout.addWidget(self.scale_label)
        outer.addWidget(frame)

        note = label("Theme and the data folder are app-wide: find them under Home, Settings.", role="muted")
        outer.addWidget(note)
        outer.addStretch(1)

    def set_mechanism(self, mechanism):
        low, high = mechanism.JOG_RANGE
        unit = mechanism.description.native_unit
        self.steps_hint.setText(f"Four increasing steps in {unit} ({low:,}–{high:,}) for {mechanism.description.name}.")
        for entry, step in zip(self.step_entries, mechanism.jog_steps()):
            entry.setText(str(step))
        self.refresh_scale()

    def refresh_scale(self):
        mechanism = self.window.mechanism
        per_mm = mechanism.mm_to_native(1) - mechanism.mm_to_native(0)
        self.scale_label.setText(
            f"Display scale: about {per_mm:,} {mechanism.description.native_unit} per nominal mm. "
            "Millimetres are nominal: an endpoint-based estimate, not an independent measurement.")

    def save_steps(self):
        try:
            steps = tuple(int(entry.text().strip().replace(",", "")) for entry in self.step_entries)
        except ValueError:
            steps = ()
        try:
            self.window.mechanism.set_jog_steps(steps)
        except ValueError as exc:
            self.window.notify(str(exc))
            return
        self.window.control.relabel_steps()
        if self.window.save_mechanism():
            self.window.notify("Jog steps saved.")
