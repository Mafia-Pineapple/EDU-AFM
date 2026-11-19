"""The Control page, laid out like a slicer's device page.

Left column: the 3D view of a scan (fed by the simulated sample until a scanner exists) above the
position history.
Right column: the live reading, then the jog dial (toward the top in its upper half, Home at the hub,
toward the bottom in its lower half) with the end buttons beside it, then target and speed.
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QComboBox, QFrame, QHBoxLayout, QLineEdit, QPushButton, QSlider, QStackedWidget,
                               QVBoxLayout, QWidget)

from ..mechanisms.base import End, Reference
from ..simulation import SimulatedScan
from ..trials import parse_number
from . import theme
from .surface_view import SurfaceView
from .widgets import Badge, JogDial, PositionChart, TravelBar, card, label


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

        # 3D view of a scan. The only source so far is the simulated sample: nothing here is instrument data.
        self.view_card, view = card(margins=(0, 0, 0, 0), spacing=0)
        head = QHBoxLayout()
        head.setContentsMargins(14, 7, 10, 7)
        head.setSpacing(10)
        head.addWidget(label("3D view", role="heading"))
        head.addStretch(1)
        self.view_caption = label("Simulated sample", role="caption")
        head.addWidget(self.view_caption)
        self.scan_button = QPushButton("Run scan")
        self.scan_button.setProperty("role", "quiet")
        self.scan_button.setFixedWidth(84)
        self.scan_button.setToolTip("Scan the simulated sample line by line. This does not move the instrument.")
        self.scan_button.clicked.connect(self.toggle_scan)
        head.addWidget(self.scan_button)
        view.addLayout(head)
        self.view_stack = QStackedWidget()
        self.view_stack.setMinimumHeight(150)
        empty = QFrame()
        empty.setObjectName("viewport")
        inside = QVBoxLayout(empty)
        inside.addStretch(1)
        self.view_label = label("No scan yet")
        self.view_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inside.addWidget(self.view_label)
        hint = label("Run a scan of the simulated sample to see it here. No scanner is connected to the app yet.",
                     role="caption")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        inside.addWidget(hint)
        inside.addStretch(1)
        self.view_stack.addWidget(empty)
        self.surface_view = SurfaceView()
        self.view_stack.addWidget(self.surface_view)
        view.addWidget(self.view_stack, 1)
        left.addWidget(self.view_card, 1)
        self.scan = SimulatedScan()
        self.scan_timer = QTimer(self)
        self.scan_timer.setInterval(40)        # one line per tick: a 128-line scan takes about five seconds
        self.scan_timer.timeout.connect(self.scan_step)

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

        # Jog controls: a round dial with the travel bar on one side and the end buttons on the other.
        # The card takes the spare height in the column, so the dial grows with the window.
        self.motion_card, motion = card(margins=(14, 12, 14, 12), spacing=0)
        row = QHBoxLayout()
        row.setSpacing(12)
        self.travel_bar = TravelBar()
        row.addWidget(self.travel_bar)
        self.dial = JogDial()
        self.dial.jog_clicked.connect(self.jog)
        self.dial.home_clicked.connect(self.home)
        self.jog_buttons = [(region, sign, index) for (sign, index), region in self.dial.jog.items()]
        self.home_button = self.dial.home
        self.home_button.setToolTip("Home both ends: measure the travel between the two limit switches")
        row.addWidget(self.dial, 1)
        side = QVBoxLayout()
        self.end_buttons = {}
        for end in End:
            button = QPushButton()
            button.setMinimumHeight(40)
            button.setFixedWidth(104)       # the same width whatever the end names are
            button.clicked.connect(lambda _=False, end=end: self.seek(end))
            self.end_buttons[end] = button
        side.addWidget(self.end_buttons[End.LOW])
        side.addStretch(1)
        side.addWidget(self.end_buttons[End.HIGH])
        row.addLayout(side)
        motion.addLayout(row)
        right.addWidget(self.motion_card, 1)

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

        saved = window.state["chart"]
        self.chart_range.setCurrentIndex(PositionChart.WINDOWS.index(saved["minutes"]))
        self.chart.set_window(saved["minutes"])
        self.chart_shown = True
        self.show_chart(saved["visible"])
        self.chart_range.currentIndexChanged.connect(self.change_chart_range)
        self.chart_toggle.clicked.connect(lambda: self.show_chart(not self.chart_shown, save=True))

    # 3D view --------------------------------------------------------------------

    def toggle_scan(self):
        if self.scan_timer.isActive():
            self.end_scan("stopped at")
            return
        self.scan.restart()
        self.view_stack.setCurrentWidget(self.surface_view)
        self.scan_button.setText("Stop scan")
        self.scan_timer.start()

    def scan_step(self):
        line = self.scan.scan_line()
        if line is not None:
            self.surface_view.show_heights(self.scan.heights_nm)
            self.view_caption.setText(f"Simulated sample  ·  line {line + 1} of {self.scan.lines}")
        if self.scan.done:
            self.end_scan("complete,")

    def end_scan(self, how):
        self.scan_timer.stop()
        self.scan_button.setText("Run scan")
        self.view_caption.setText(f"Simulated sample  ·  {how} line {self.scan.next_line} of {self.scan.lines}")

    # Position history -----------------------------------------------------------

    def show_chart(self, shown, save=False):
        """Hide or show the chart. The 3D view takes the freed space."""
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
            button.setText(f"{sign * distance:+.3f}")
            toward = mechanism.description.end_name(End.LOW if sign < 0 else End.HIGH)
            button.setToolTip(f"Jog toward the {toward}: {sign * steps[index]:+,} {mechanism.description.native_unit} "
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
