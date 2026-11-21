"""The 3D view of a scan, as a card: the surface, a caption saying where the data comes from, and Run scan.

The only source so far is the simulated sample. Nothing shown here is instrument data, and running a
scan does not move the instrument.
"""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QStackedWidget, QVBoxLayout

from ..simulation import SimulatedScan
from .surface_view import SurfaceView
from .widgets import label


class ScanPanel(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        view = QVBoxLayout(self)
        view.setContentsMargins(0, 0, 0, 0)
        view.setSpacing(0)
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
        self.scan = SimulatedScan()
        self.scan_timer = QTimer(self)
        self.scan_timer.setInterval(40)        # one line per tick: a 128-line scan takes about five seconds
        self.scan_timer.timeout.connect(self.scan_step)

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
