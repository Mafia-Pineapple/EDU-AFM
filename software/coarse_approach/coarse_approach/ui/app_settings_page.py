"""App-wide settings, under Home: the theme and where logs and trial files are saved."""

import os

from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .widgets import card, label


class AppSettingsPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        outer.addWidget(label("Settings", role="pagetitle"))
        outer.addWidget(label("These apply to the whole app. Each module keeps its own settings on its own page.",
                              role="muted"))

        frame, layout = card()
        row = QHBoxLayout()
        row.addWidget(label("Theme", role="heading"))
        self.theme_picker = QComboBox()
        self.theme_picker.addItems(["Dark", "Light"])
        self.theme_picker.setCurrentText(window.state["theme"].capitalize())
        self.theme_picker.currentTextChanged.connect(lambda text: window.set_theme(text.lower()))
        row.addWidget(self.theme_picker)
        row.addStretch(1)
        layout.addLayout(row)
        outer.addWidget(frame)

        frame, layout = card()
        layout.addWidget(label("Data folder", role="heading"))
        layout.addWidget(label("Session logs and trial files are saved here.", role="muted"))
        row = QHBoxLayout()
        self.data_label = label(window.state["data_dir"])
        self.data_label.setWordWrap(True)
        row.addWidget(self.data_label, 1)
        self.change_button = QPushButton("Change…")
        self.change_button.clicked.connect(self.change_folder)
        row.addWidget(self.change_button)
        opener = QPushButton("Open")
        opener.clicked.connect(self.open_folder)
        row.addWidget(opener)
        layout.addLayout(row)
        outer.addWidget(frame)

        frame, layout = card()
        layout.addWidget(label("Where settings are kept", role="heading"))
        kept = label(str(window.store.path), role="muted")
        kept.setWordWrap(True)
        layout.addWidget(kept)
        outer.addWidget(frame)
        outer.addStretch(1)

    def update_enabled(self):
        # A modal dialog would put Stop out of reach, so none may open while a command runs.
        self.change_button.setEnabled(not self.window.busy)

    def change_folder(self):
        if self.window.busy:
            return
        chosen = QFileDialog.getExistingDirectory(self, "Choose the data folder", self.window.state["data_dir"])
        if chosen:
            self.window.state["data_dir"] = chosen
            self.window.save_state()
            self.data_label.setText(chosen)
            self.window.refresh_runs()

    def open_folder(self):
        try:
            folder = self.window.store.data_dir(self.window.state)
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(folder)
        except (OSError, AttributeError) as exc:
            self.window.notify(f"Could not open the data folder: {exc}")
