"""Start the EDU-AFM Coarse Approach bench app."""

import argparse
import ctypes
import os
from pathlib import Path
import sys

from PySide6.QtCore import QStandardPaths, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from coarse_approach.storage import Store
from coarse_approach.ui.main_window import MainWindow, asset


APP_ID = "EDUAFM.CoarseApproach"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings-dir", type=Path, help="where settings.json is kept")
    parser.add_argument("--data-dir", type=Path, help="default folder for logs and trial files")
    parser.add_argument("--smoke", action="store_true",
                        help="connect the simulated stage, read it three times, and exit")
    options = parser.parse_args(argv)

    if sys.platform == "win32":
        # Gives the taskbar its own icon and grouping rather than Python's.
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("EDU-AFM Coarse Approach")
    if asset("icon.ico").exists():
        app.setWindowIcon(QIcon(str(asset("icon.ico"))))

    settings_dir = options.settings_dir or Path(os.environ.get("APPDATA", Path.home())) / "EDU-AFM" / "CoarseApproach"
    documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
    data_dir = options.data_dir or Path(documents or Path.home()) / "EDU-AFM Coarse Approach"
    store = Store(settings_dir, data_dir)
    window = MainWindow(store, store.load())
    window.show_as_saved()

    if options.smoke:
        return smoke(app, window)
    return app.exec()


def smoke(app, window):
    """A self-check for the packaged build: the simulated stage must connect and report readings."""
    readings = []
    outcome = {"code": 1}

    def watch(kind, payload):
        if kind == "reading":
            readings.append(payload)
            if len(readings) == 3:
                outcome["code"] = 0
                window.close()
        elif kind == "fault":
            if sys.stderr is not None:      # a windowed build has no console
                print(f"Smoke check failed: {payload}", file=sys.stderr)
            window.close()
        elif kind == "closed":
            QTimer.singleShot(0, app.quit)

    window.bridge.event.connect(watch)
    window.select_mechanism("simulated")
    window.connect_button.click()
    QTimer.singleShot(15_000, app.quit)
    app.exec()
    return outcome["code"]


if __name__ == "__main__":
    sys.exit(main())
