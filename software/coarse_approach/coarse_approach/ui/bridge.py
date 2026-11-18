"""Carries session events from the worker thread to the window as Qt signals."""

from PySide6.QtCore import QObject, Signal

from ..session import SessionCore


class SessionBridge(QObject):
    event = Signal(str, object)     # emitted on the worker thread, delivered queued on the GUI thread

    def __init__(self, parent=None):
        super().__init__(parent)
        self.core = None
        self.active = False
        self.event.connect(self._track)

    def _track(self, kind, payload):
        if kind == "closed":
            self.active = False

    def open(self, make, logs_dir):
        self.core = SessionCore(make, logs_dir, self.event.emit)
        self.active = True
        self.core.start()
        return self.core.mechanism

    def submit(self, label, command):
        return bool(self.active and self.core.submit(label, command))

    def stop(self):
        if self.active:
            self.core.stop()

    def close(self):
        if self.active:
            self.core.close()
