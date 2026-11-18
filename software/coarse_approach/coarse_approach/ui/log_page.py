"""The Log page: the live session log and a button to open the saved file."""

import os

from PySide6.QtWidgets import QHBoxLayout, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from .widgets import card, label


class LogPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.path = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        frame, layout = card()
        row = QHBoxLayout()
        row.addWidget(label("Session log", role="heading"))
        self.path_label = label("No session yet.", role="muted")
        row.addWidget(self.path_label, 1)
        self.open_button = QPushButton("Open session log")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self.open)
        row.addWidget(self.open_button)
        layout.addLayout(row)
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(500)
        layout.addWidget(self.view, 1)
        outer.addWidget(frame)

    def set_path(self, path):
        self.path = path
        self.path_label.setText(str(path))
        self.open_button.setEnabled(True)

    def append(self, message):
        self.view.appendPlainText(message)

    def open(self):
        if self.path:
            try:
                os.startfile(self.path)
            except (OSError, AttributeError) as exc:
                self.window.notify(f"Could not open the session log: {exc}")
