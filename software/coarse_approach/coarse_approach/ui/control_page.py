"""The Control page, laid out like a slicer's device page.

Left column: the camera view (a placeholder until a camera exists) above the position history.
Right column: the live reading, then the jog controls stacked the way the stage moves
(toward the top above, Home in the middle, toward the bottom below), then target and speed.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QPushButton, QSizePolicy,
                               QSlider, QVBoxLayout, QWidget)

from ..mechanisms.base import End, Reference
from ..trials import parse_number
from . import theme
from .widgets import Badge, PositionChart, TravelBar, card, label


JOG_MARKS = ("▂", "▂▅", "▂▅▇", "▂▄▆█")      # step size at a glance, smallest to largest
HOME_QUESTION = ("Home both ends? The app seeks the nearest estimated end first, then traverses "
                 "to the other. This can take several minutes.")


class ControlPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.extra_buttons = []
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)
        left = QVBoxLayout()
        left.setSpacing(12)
        right = QVBoxLayout()
        right.setSpacing(12)
        outer.addLayout(left, 3)
        outer.addLayout(right, 2)

        # Camera: a placeholder. Nothing is captured or shown until a camera driver exists.
        self.camera_card, camera = card(margins=(0, 0, 0, 0), spacing=0)
        head = QHBoxLayout()
        head.setContentsMargins(14, 9, 14, 9)
        head.addWidget(label("Camera", role="heading"))
        head.addStretch(1)
        head.addWidget(label("Placeholder", role="caption"))
        camera.addLayout(head)
        view = QFrame()
        view.setObjectName("camera")
        view.setMinimumHeight(150)
        inside = QVBoxLayout(view)
        inside.addStretch(1)
        self.camera_label = label("No camera connected")
        self.camera_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inside.addWidget(self.camera_label)
        hint = label("A live view of the tip and sample will appear here once a camera is added.", role="caption")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        inside.addWidget(hint)
        inside.addStretch(1)
        camera.addWidget(view, 1)
        left.addWidget(self.camera_card, 1)

        # Position history: the window is selectable and the chart can be hidden.
        self.chart_card, chart_layout = card(margins=(14, 8, 14, 6), spacing=2)
        head = QHBoxLayout()
        head.setSpacing(8)
        self.chart_title = label("Position history", role="heading")
        head.addWidget(self.chart_title)
        head.addStretch(1)
        self.chart_range = QComboBox()
        self.chart_range.setProperty("role", "quiet")
        for minutes in PositionChart.WINDOWS:
            self.chart_range.addItem(f"{minutes} min", minutes)
        head.addWidget(self.chart_range)
        self.chart_toggle = QPushButton("Hide")
        self.chart_toggle.setProperty("role", "quiet")
        self.chart_toggle.setFixedWidth(62)
        head.addWidget(self.chart_toggle)
        chart_layout.addLayout(head)
        self.chart = PositionChart()
        self.chart.setMaximumHeight(190)
        chart_layout.addWidget(self.chart, 1)
        left.addWidget(self.chart_card)

        # Live reading.
        self.status_card, status = card("readout", margins=(16, 12, 16, 12), spacing=4)
        head = QHBoxLayout()
        head.addWidget(label("Position", role="caption"))
        head.addStretch(1)
        self.state_chip = label("", role="chip")
        head.addWidget(self.state_chip)
        status.addLayout(head)
        big = QHBoxLayout()
        big.setSpacing(8)
        self.mm_label = label("—", name="mm")
        big.addWidget(self.mm_label)
        self.mm_unit = label("nominal mm", name="mmunit")
        big.addWidget(self.mm_unit, 0, Qt.AlignmentFlag.AlignBottom)
        big.addStretch(1)
        status.addLayout(big)
        self.position_label = label("—", name="digits")
        status.addWidget(self.position_label)
        badges = QHBoxLayout()
        badges.setSpacing(6)
        self.low_badge, self.high_badge = Badge("low"), Badge("high")
        badges.addWidget(self.low_badge)
        badges.addWidget(self.high_badge)
        badges.addStretch(1)
        status.addSpacing(4)
        status.addLayout(badges)
        self.reference_label = label("Connect to read the stage.", role="caption")
        self.reference_label.setWordWrap(True)
        status.addWidget(self.reference_label)
        right.addWidget(self.status_card)

        # Jog controls, stacked the way the stage moves, with the travel bar alongside.
        self.motion_card, motion = card(margins=(14, 12, 14, 12), spacing=0)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        self.travel_bar = TravelBar()
        grid.addWidget(self.travel_bar, 0, 0, 5, 1)
        self.jog_buttons = []
        self.jog_titles = {}
        self.end_buttons = {}
        rows = {}
        for end, sign in ((End.LOW, -1), (End.HIGH, 1)):
            self.jog_titles[end] = label("", role="caption")
            row = QHBoxLayout()
            row.setSpacing(6)
            # Toward the top the largest step comes first, toward the bottom the smallest: the rows mirror.
            order = range(3, -1, -1) if end is End.LOW else range(4)
            for index in order:
                button = QPushButton()
                button.setProperty("role", "jog")
                button.setMinimumHeight(44)
                button.clicked.connect(lambda _=False, sign=sign, index=index: self.jog(sign, index))
                row.addWidget(button, 1)
                self.jog_buttons.append((button, sign, index))
            rows[end] = row
            button = QPushButton()
            button.setMinimumHeight(36)
            # Equal widths whatever the end names are, so Home stays centred between them.
            button.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            button.setMinimumWidth(84)
            button.clicked.connect(lambda _=False, end=end: self.seek(end))
            self.end_buttons[end] = button
        ends = QHBoxLayout()
        ends.setSpacing(6)
        self.home_button = QPushButton("Home")
        self.home_button.setToolTip("Home both ends: measure the travel between the two limit switches")
        self.home_button.setProperty("role", "primary")
        self.home_button.setMinimumHeight(36)
        self.home_button.setFixedWidth(110)
        self.home_button.clicked.connect(self.home)
        ends.addWidget(self.end_buttons[End.LOW], 1)
        ends.addWidget(self.home_button)
        ends.addWidget(self.end_buttons[End.HIGH], 1)
        grid.addWidget(self.jog_titles[End.LOW], 0, 1)
        grid.addLayout(rows[End.LOW], 1, 1)
        grid.addLayout(ends, 2, 1)
        grid.addLayout(rows[End.HIGH], 3, 1)
        grid.addWidget(self.jog_titles[End.HIGH], 4, 1)
        grid.setColumnStretch(1, 1)
        motion.addLayout(grid)
        right.addWidget(self.motion_card)

        # Target and speed.
        self.target_card, layout = card(margins=(14, 12, 14, 12), spacing=10)
        self.target_group = QWidget()
        target = QHBoxLayout(self.target_group)
        target.setContentsMargins(0, 0, 0, 0)
        target.setSpacing(10)
        caption = label("Target", role="muted")
        caption.setFixedWidth(48)
        target.addWidget(caption)
        self.target_entry = QLineEdit()
        self.target_entry.setPlaceholderText("0–50")
        self.target_entry.returnPressed.connect(self.go)
        target.addWidget(self.target_entry, 1)
        target.addWidget(label("nominal mm", role="muted"))
        self.go_button = QPushButton("Go")
        self.go_button.setProperty("role", "primary")
        self.go_button.setFixedWidth(64)
        self.go_button.clicked.connect(self.go)
        target.addWidget(self.go_button)
        layout.addWidget(self.target_group)
        self.speed_group = QWidget()
        speed = QHBoxLayout(self.speed_group)
        speed.setContentsMargins(0, 0, 0, 0)
        speed.setSpacing(10)
        caption = label("Speed", role="muted")
        caption.setFixedWidth(48)
        speed.addWidget(caption)
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(1, 10)
        self.speed_slider.setPageStep(1)
        self.speed_slider.valueChanged.connect(self.change_speed)
        speed.addWidget(self.speed_slider, 1)
        self.speed_label = label("100%")
        self.speed_label.setFixedWidth(44)
        self.speed_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        speed.addWidget(self.speed_label)
        layout.addWidget(self.speed_group)
        self.extras = QHBoxLayout()
        self.extras.setSpacing(8)
        layout.addLayout(self.extras)
        self.outcome_label = label("", role="caption")
        self.outcome_label.setWordWrap(True)
        layout.addWidget(self.outcome_label)
        right.addWidget(self.target_card)
        right.addStretch(1)

        saved = window.state["chart"]
        self.chart_range.setCurrentIndex(PositionChart.WINDOWS.index(saved["minutes"]))
        self.chart.set_window(saved["minutes"])
        self.chart_shown = True
        self.show_chart(saved["visible"])
        self.chart_range.currentIndexChanged.connect(self.change_chart_range)
        self.chart_toggle.clicked.connect(lambda: self.show_chart(not self.chart_shown, save=True))

    # Position history -----------------------------------------------------------

    def show_chart(self, shown, save=False):
        """Hide or show the chart. The camera panel takes the freed space."""
        self.chart_shown = shown
        self.chart.setVisible(shown)
        self.chart_range.setVisible(shown)
        self.chart_toggle.setText("Hide" if shown else "Show")
        if save:
            self.window.state["chart"]["visible"] = shown
            self.window.save_state()

    def change_chart_range(self, index):
        minutes = self.chart_range.itemData(index)
        self.chart.set_window(minutes)
        self.window.state["chart"]["minutes"] = minutes
        self.window.save_state()

    # Mechanism ----------------------------------------------------------------

    def set_mechanism(self, mechanism):
        description = mechanism.description
        self.low_badge.name, self.high_badge.name = description.low_name, description.high_name
        self.travel_bar.set_ends(description.low_name, description.high_name)
        for end in End:
            name = description.end_name(end)
            self.jog_titles[end].setText(f"Jog toward {name} (nominal mm)")
            self.end_buttons[end].setText(f"To {name}")
            self.end_buttons[end].setToolTip(f"Move to the {name} end")
        self.target_entry.setPlaceholderText(f"0–{description.travel_mm:g}")
        self.home_button.setVisible(description.can_home)
        self.speed_group.setVisible(description.can_set_speed)
        self.speed_slider.blockSignals(True)
        self.speed_slider.setValue(mechanism.speed_percent // 10)
        self.speed_slider.blockSignals(False)
        self.speed_label.setText(f"{mechanism.speed_percent}%")
        for button in self.extra_buttons:
            button.deleteLater()
        self.extra_buttons = []
        for text, command in mechanism.extra_actions():
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, text=text, command=command:
                                   self.window.request(text, lambda mechanism, run: command(run)))
            self.extras.addWidget(button)
            self.extra_buttons.append(button)
        self.relabel_steps()
        self.show_reading(None)

    def relabel_steps(self):
        mechanism = self.window.mechanism
        steps = mechanism.jog_steps()
        for button, sign, index in self.jog_buttons:
            distance = mechanism.native_to_mm(steps[index]) - mechanism.native_to_mm(0)
            button.setText(f"{JOG_MARKS[index]}\n{sign * distance:+.3f}")
            button.setToolTip(f"{sign * steps[index]:+,} {mechanism.description.native_unit} "
                              f"(about {distance:.3f} nominal mm)")

    # Readings -----------------------------------------------------------------

    def show_reading(self, reading):
        description = self.window.mechanism.description
        if reading is None:
            self.mm_label.setText("—")
            self.position_label.setText("—")
            self.reference_label.setText("Connect to read the stage.")
            self.low_badge.show_state(None)
            self.high_badge.show_state(None)
            self.chart.clear()
        else:
            self.mm_label.setText(f"{reading.mm:,.3f}")
            self.position_label.setText(f"{reading.native:,} {description.native_unit}")
            self.reference_label.setText(f"{reading.reference.value}  ·  {reading.note}  ·  {reading.raw}")
            self.low_badge.show_state(reading.low_limit)
            self.high_badge.show_state(reading.high_limit)
            self.chart.add(reading.mm)
            self.relabel_steps()        # the scale changes once both ends are measured
        self.travel_bar.show_reading(reading, description.travel_mm)

    def update_enabled(self):
        window = self.window
        reading = window.last_reading
        ready = window.can_command()
        low = bool(reading and reading.low_limit)
        high = bool(reading and reading.high_limit)
        for button, sign, _ in self.jog_buttons:
            button.setEnabled(ready and not (low if sign < 0 else high))
        self.end_buttons[End.LOW].setEnabled(ready and not low)
        self.end_buttons[End.HIGH].setEnabled(ready and not high)
        self.home_button.setEnabled(ready)
        homed = bool(reading and reading.reference is Reference.BOTH_ENDS)
        self.target_entry.setEnabled(ready and homed)
        self.go_button.setEnabled(ready and homed)
        self.speed_slider.setEnabled(not window.busy and not (reading and reading.moving))
        for button in self.extra_buttons:
            button.setEnabled(ready)
        state, text, _ = window.coarse_status()
        if self.state_chip.text() != text or self.state_chip.property("state") != state:
            self.state_chip.setText(text)
            theme.restyle(self.state_chip, state=state)

    # Commands -----------------------------------------------------------------

    def jog(self, sign, index):
        mechanism = self.window.mechanism
        delta = sign * mechanism.jog_steps()[index]
        self.window.request(f"Jog {delta:+,} {mechanism.description.native_unit}",
                            lambda mechanism, run: mechanism.jog(delta, run))

    def seek(self, end):
        name = self.window.mechanism.description.end_name(end)
        self.window.request(f"Move to the {name} end", lambda mechanism, run: mechanism.seek_end(end, run),
                            full_travel=True)

    def home(self):
        self.window.request("Home both ends", lambda mechanism, run: mechanism.home(run),
                            full_travel=True, question=HOME_QUESTION)

    def go(self):
        description = self.window.mechanism.description
        try:
            goal = parse_number(self.target_entry.text())
            if not 0 <= goal <= description.travel_mm:
                raise ValueError(f"Enter a target from 0 to {description.travel_mm:g} nominal mm.")
        except ValueError as exc:
            self.window.notify(f"Target position: {exc}")
            return
        self.window.request(f"Move to {goal:g} nominal mm from the {description.low_name}",
                            lambda mechanism, run: mechanism.move_to_mm(goal, run))

    def change_speed(self, value):
        percent = value * 10
        self.window.mechanism.speed_percent = percent
        self.speed_label.setText(f"{percent}%")
        self.window.save_mechanism()
