"""The Trials page: set up a repeatability run, watch rows arrive, see the running summary."""

from datetime import datetime, timezone
import os

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout, QHeaderView, QLineEdit, QPushButton,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .. import trials
from ..mechanisms.base import End, Reference
from .widgets import card, label


KIND_LABELS = ((trials.SAME_DIRECTION, "Same direction"), (trials.REVERSAL, "Reversal"))
TEXT_FIELDS = ("target", "backoff", "repeats", "dwell", "mechanism_id", "payload", "notes")
DEFAULTS = dict(target="25", backoff="1", repeats="30", dwell="2", mechanism_id="", payload="", notes="")
PHASES = dict(backoff="backing off", approach="approaching", settle="settling", dwell="dwelling")
TABLE = ("Trial", "Direction", "Settled", "Error", "After dwell", "Valid", "Note")
LEAVE, ZERO = "Leave as found", "Set to zero for this run"


class TrialsPage(QWidget):
    row = Signal(dict)          # emitted by the trial runner on the worker thread
    phase = Signal(int, str)

    def __init__(self, window):
        super().__init__()
        self.window = window
        self.rows = []
        self.total = 0
        self.row.connect(self.add_row)
        self.phase.connect(self.show_phase)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)

        frame, layout = card()
        layout.addWidget(label("Repeatability trial", role="heading"))
        self.hint = label("", name="notice")
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)

        def field(row, column, caption, widget, width=110):
            grid.addWidget(label(caption, role="muted"), row, column * 2)
            if width:
                widget.setFixedWidth(width)
            grid.addWidget(widget, row, column * 2 + 1)
            return widget

        self.kind = field(0, 0, "Type", QComboBox(), 150)
        for value, text in KIND_LABELS:
            self.kind.addItem(text, value)
        self.approach_from = field(0, 1, "Approach from", QComboBox(), 150)
        self.target = field(1, 0, "Target (nominal mm)", QLineEdit())
        self.backoff = field(1, 1, "Back-off (mm)", QLineEdit())
        self.repeats = field(1, 2, "Repeats", QLineEdit(), 80)
        self.dwell = field(1, 3, "Dwell (s)", QLineEdit(), 80)
        self.mechanism_id = field(2, 0, "Mechanism ID", QLineEdit(), 150)
        self.payload = field(2, 1, "Payload (kg)", QLineEdit())
        self.notes = QLineEdit()
        grid.addWidget(label("Notes", role="muted"), 2, 4)
        grid.addWidget(self.notes, 2, 5, 1, 3)
        self.compensation_caption = label("Controller backlash compensation", role="muted")
        grid.addWidget(self.compensation_caption, 3, 0, 1, 2)
        self.compensation_choice = QComboBox()
        self.compensation_choice.addItems([LEAVE, ZERO])
        self.compensation_choice.setFixedWidth(220)
        self.compensation_choice.currentTextChanged.connect(lambda _: self.refresh_compensation())
        grid.addWidget(self.compensation_choice, 3, 2, 1, 3)
        grid.setColumnStretch(8, 1)
        layout.addLayout(grid)
        self.compensation_note = label("", name="notice")
        self.compensation_note.setWordWrap(True)
        layout.addWidget(self.compensation_note)

        row = QHBoxLayout()
        self.start_button = QPushButton("Start trials")
        self.start_button.setProperty("role", "primary")
        self.start_button.clicked.connect(self.start)
        row.addWidget(self.start_button)
        self.progress = label("", role="muted")
        row.addWidget(self.progress, 1)
        self.open_folder_button = QPushButton("Open trials folder")
        self.open_folder_button.clicked.connect(self.open_folder)
        row.addWidget(self.open_folder_button)
        layout.addLayout(row)
        outer.addWidget(frame)

        frame, layout = card()
        self.summary = label("No trials yet.", role="heading")
        layout.addWidget(self.summary)
        note = label("Readings are the controller's own encoder values. They show the sequence ran and how the "
                     "controller settled; they are not independent evidence of position.", role="muted")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.table = QTableWidget(0, len(TABLE))
        self.table.setHorizontalHeaderLabels(TABLE)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        outer.addWidget(frame, 1)

    # Mechanism ----------------------------------------------------------------

    def set_mechanism(self, mechanism):
        description = mechanism.description
        chosen = self.approach_from.currentIndex()
        self.approach_from.clear()
        for end in (End.LOW, End.HIGH):
            self.approach_from.addItem(f"The {description.end_name(end)} side", end)
        saved = self.window.state["trials"].get(description.key, {})
        for name in TEXT_FIELDS:
            value = saved.get(name, DEFAULTS[name])
            getattr(self, name).setText(value if isinstance(value, str) else DEFAULTS[name])
        for box, key in ((self.kind, "kind"), (self.approach_from, "approach_from")):
            index = saved.get(key, max(chosen, 0) if box is self.approach_from else 0)
            box.setCurrentIndex(index if type(index) is int and 0 <= index < box.count() else 0)
        self.mechanism_id.setPlaceholderText("SIMULATED" if description.simulated else "e.g. MTS50-reference")
        self.mechanism_id.setEnabled(not description.simulated)
        self.update_enabled()

    def set_compensation(self, value):
        """Called with the value the session read from the controller, or None."""
        has = value is not None
        self.compensation_caption.setVisible(has)
        self.compensation_choice.setVisible(has)
        if not has:
            self.compensation_choice.setCurrentText(LEAVE)
        self.refresh_compensation()

    def refresh_compensation(self):
        value = self.window.compensation
        unit = self.window.mechanism.description.native_unit
        if not value:
            text = ""
        elif self.compensation_choice.currentText() == LEAVE:
            text = (f"Controller backlash compensation is {value} {unit}. Final approaches may all come from "
                    "the same side; reversal results are controller-compensated.")
        else:
            text = (f"Compensation ({value} {unit}) will be set to zero for the run and restored afterwards. "
                    "Check the session log shows both changes.")
        self.compensation_note.setText(text)
        self.compensation_note.setVisible(bool(text))

    def update_enabled(self):
        window = self.window
        reading = window.last_reading
        homed = bool(reading and reading.reference is Reference.BOTH_ENDS)
        if not window.bridge.active:
            hint = "Connect, then Home both ends on the Control page before running trials."
        elif not homed:
            hint = "Home both ends on the Control page before running trials."
        else:
            hint = ""
        self.hint.setText(hint)
        self.hint.setVisible(bool(hint))
        self.start_button.setEnabled(window.can_command() and homed)

    # Running ------------------------------------------------------------------

    def plan(self):
        repeats = trials.parse_number(self.named("Repeats", self.repeats))
        if repeats != int(repeats):
            raise ValueError("Repeats must be a whole number.")
        payload = self.payload.text().strip()
        return trials.TrialPlan(
            kind=self.kind.currentData(),
            target_mm=trials.parse_number(self.named("Target", self.target)),
            backoff_mm=trials.parse_number(self.named("Back-off", self.backoff)),
            approach_from=self.approach_from.currentData(),
            repeats=int(repeats),
            dwell_s=trials.parse_number(self.named("Dwell", self.dwell)),
            mechanism_id=self.mechanism_id.text(),
            payload_kg=trials.parse_number(self.named("Payload", self.payload)) if payload else None,
            notes=self.notes.text(),
            zero_compensation=self.compensation_choice.currentText() == ZERO,
        )

    @staticmethod
    def named(name, entry):
        """Prefix parse errors with the field they came from."""
        try:
            trials.parse_number(entry.text())
        except ValueError as exc:
            raise ValueError(f"{name}: {exc}") from None
        return entry.text()

    def start(self):
        window = self.window
        if not window.can_command():
            return
        mechanism = window.mechanism
        try:
            plan = self.plan()
            trials.validate(plan, mechanism, window.last_reading,
                            has_compensation=window.compensation is not None)
            folder = window.store.trials_dir(window.state)
            path = trials.csv_path(folder, plan, mechanism, datetime.now(timezone.utc))
        except (ValueError, OSError) as exc:
            window.notify(f"Trial not started. {exc}")
            return
        self.remember()
        kind = dict(KIND_LABELS)[plan.kind].lower()

        def command(mechanism, run):
            return trials.run_trials(mechanism, plan, run, path, self.row.emit, on_phase=self.phase.emit)

        if window.request(f"Run {plan.repeats} {kind} trials", command, full_travel=True):
            self.rows = []
            self.total = plan.repeats
            self.table.setRowCount(0)
            self.summary.setText("Running…")
            self.progress.setText(f"Starting · saving to {path.name}")

    def remember(self):
        saved = {name: getattr(self, name).text() for name in TEXT_FIELDS}
        saved.update(kind=self.kind.currentIndex(), approach_from=self.approach_from.currentIndex())
        self.window.state["trials"][self.window.mechanism.description.key] = saved
        self.window.save_state()

    def show_phase(self, trial, phase):
        self.progress.setText(f"Trial {trial} of {self.total} · {PHASES.get(phase, phase)}")

    def add_row(self, row):
        self.rows.append(row)
        index = self.table.rowCount()
        self.table.insertRow(index)
        direction = "increasing" if str(row["direction"]) == "1" else "decreasing"
        values = (row["trial_id"], direction, row["settled_native"], row["settle_error_native"],
                  row["dwell_end_native"], "yes" if str(row["valid"]) == "1" else "no",
                  str(row["notes"]).removeprefix(trials.NOTE_PREFIX))
        for column, value in enumerate(values):
            self.table.setItem(index, column, QTableWidgetItem(str(value)))
        self.table.scrollToBottom()
        self.progress.setText(f"Trial {row['trial_id']} of {self.total} recorded")
        self.show_summary()

    def show_summary(self):
        summary = trials.summarize(self.rows)
        mechanism = self.window.mechanism
        unit = mechanism.description.native_unit
        if not summary.n:
            self.summary.setText("No valid trials yet.")
            return
        per_native_um = (mechanism.native_to_mm(1) - mechanism.native_to_mm(0)) * 1000
        sd = "—" if summary.sd is None else f"{summary.sd:.1f}"
        sd_um = "—" if summary.sd is None else f"{summary.sd * per_native_um:.2f}"
        self.summary.setText(
            f"n = {summary.n}  ·  mean error {summary.mean:+.1f} {unit}  ·  SD {sd}  ·  range {summary.span} {unit}"
            f"   (≈ SD {sd_um} µm, range {summary.span * per_native_um:.2f} µm nominal)")

    def open_folder(self):
        try:
            os.startfile(self.window.store.trials_dir(self.window.state))
        except (OSError, AttributeError) as exc:
            self.window.notify(f"Could not open the trials folder: {exc}")
