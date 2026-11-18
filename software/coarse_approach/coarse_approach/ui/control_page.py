"""The Control page: live readout, travel bar, chart, jogs, end moves, Home, target and speed."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLineEdit, QPushButton, QSlider, QVBoxLayout, QWidget

from ..mechanisms.base import End, Reference
from ..trials import parse_number
from .widgets import Badge, PositionChart, TravelBar, card, label


JOG_MARKS = ("▂", "▂▅", "▂▅▇", "▂▄▆█")      # step size at a glance, smallest to largest
HOME_QUESTION = ("Home both ends? The app seeks the nearest estimated end first, then traverses "
                 "to the other. This can take several minutes.")


class ControlPage(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.extra_buttons = []
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        # Readout
        readout, column = card("readout", margins=(20, 12, 20, 8), spacing=4)
        top = QHBoxLayout()
        left = QVBoxLayout()
        left.setSpacing(0)
        left.addWidget(label("POSITION", role="caption"))
        self.position_label = label("—", name="digits")
        left.addWidget(self.position_label)
        self.mm_label = label("", name="mm")
        left.addWidget(self.mm_label)
        self.reference_label = label("Connect to read the stage.")
        left.addWidget(self.reference_label)
        top.addLayout(left, 1)
        badges = QVBoxLayout()
        badges.setSpacing(6)
        self.low_badge, self.high_badge = Badge("low"), Badge("high")
        badges.addStretch(1)
        badges.addWidget(self.low_badge)
        badges.addWidget(self.high_badge)
        badges.addStretch(1)
        top.addLayout(badges)
        column.addLayout(top)
        self.travel_bar = TravelBar()
        column.addWidget(self.travel_bar)
        outer.addWidget(readout)

        # Position history: the window is selectable and the whole chart can be hidden.
        self.outer = outer
        self.chart_card, chart_layout = card(margins=(14, 8, 14, 6), spacing=2)
        head = QHBoxLayout()
        head.setSpacing(8)
        self.chart_title = label("POSITION HISTORY", role="caption")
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
        chart_layout.addWidget(self.chart, 1)
        outer.addWidget(self.chart_card, 1)
        self.filler = QWidget()         # takes up the slack when the chart is hidden

        # Motion: mirrored about the centre line, top on the left and bottom on the right.
        self.motion_card, layout = card(margins=(16, 12, 16, 12), spacing=10)
        motion = self.motion_card
        jogs = QHBoxLayout()
        jogs.setSpacing(22)
        self.jog_buttons = []
        self.jog_titles = {}
        self.end_buttons = {}
        for end, sign in ((End.LOW, -1), (End.HIGH, 1)):
            group = QVBoxLayout()
            group.setSpacing(6)
            self.jog_titles[end] = label("", role="heading")
            group.addWidget(self.jog_titles[end])
            row = QHBoxLayout()
            row.setSpacing(6)
            for index in range(4):
                button = QPushButton()
                button.setProperty("role", "jog")
                button.setMinimumHeight(46)
                button.clicked.connect(lambda _=False, sign=sign, index=index: self.jog(sign, index))
                row.addWidget(button, 1)
                self.jog_buttons.append((button, sign, index))
            group.addLayout(row)
            jogs.addLayout(group, 1)
            button = QPushButton()
            button.setMinimumHeight(36)
            button.clicked.connect(lambda _=False, end=end: self.seek(end))
            self.end_buttons[end] = button
        layout.addLayout(jogs)

        ends = QHBoxLayout()
        ends.setSpacing(10)
        self.home_button = QPushButton("Home both ends")
        self.home_button.setProperty("role", "primary")
        self.home_button.setMinimumHeight(36)
        self.home_button.setFixedWidth(190)
        self.home_button.clicked.connect(self.home)
        ends.addWidget(self.end_buttons[End.LOW], 1)
        ends.addWidget(self.home_button)
        ends.addWidget(self.end_buttons[End.HIGH], 1)
        layout.addLayout(ends)

        halves = QHBoxLayout()
        halves.setSpacing(22)
        self.target_group = QWidget()
        target = QHBoxLayout(self.target_group)
        target.setContentsMargins(0, 0, 0, 0)
        target.setSpacing(10)
        target.addWidget(label("Target", role="muted"))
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
        self.speed_group = QWidget()
        speed = QHBoxLayout(self.speed_group)
        speed.setContentsMargins(0, 0, 0, 0)
        speed.setSpacing(10)
        speed.addWidget(label("Travel speed", role="muted"))
        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(1, 10)
        self.speed_slider.setPageStep(1)
        self.speed_slider.valueChanged.connect(self.change_speed)
        speed.addWidget(self.speed_slider, 1)
        self.speed_label = label("100%")
        self.speed_label.setFixedWidth(44)
        self.speed_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        speed.addWidget(self.speed_label)
        for half in (self.target_group, self.speed_group):
            half.setMinimumWidth(260)
            halves.addWidget(half, 1)
        layout.addLayout(halves)

        self.extras = QHBoxLayout()
        self.extras.setSpacing(8)
        layout.addLayout(self.extras)
        self.outcome_label = label("", role="muted")
        self.outcome_label.setWordWrap(True)
        layout.addWidget(self.outcome_label)
        outer.addWidget(motion)
        outer.addWidget(self.filler, 1)

        saved = window.state["chart"]
        self.chart_range.setCurrentIndex(PositionChart.WINDOWS.index(saved["minutes"]))
        self.chart.set_window(saved["minutes"])
        self.chart_shown = True
        self.show_chart(saved["visible"])
        self.chart_range.currentIndexChanged.connect(self.change_chart_range)
        self.chart_toggle.clicked.connect(lambda: self.show_chart(not self.chart_shown, save=True))

    # Position history -----------------------------------------------------------

    def show_chart(self, shown, save=False):
        self.chart_shown = shown
        self.chart.setVisible(shown)
        self.chart_range.setVisible(shown)
        self.chart_toggle.setText("Hide" if shown else "Show")
        self.outer.setStretchFactor(self.chart_card, 1 if shown else 0)
        self.filler.setVisible(not shown)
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
            self.end_buttons[end].setText(f"Move to {name}")
        self.target_entry.setPlaceholderText(f"0–{description.travel_mm:g}")
        self.home_button.setVisible(description.can_home)
        self.speed_slider.setVisible(description.can_set_speed)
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
            self.position_label.setText("—")
            self.mm_label.setText("")
            self.reference_label.setText("Connect to read the stage.")
            self.low_badge.show_state(None)
            self.high_badge.show_state(None)
            self.chart.clear()
        else:
            self.position_label.setText(f"{reading.native:,} {description.native_unit}")
            self.mm_label.setText(f"{reading.mm:,.3f} nominal mm")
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
