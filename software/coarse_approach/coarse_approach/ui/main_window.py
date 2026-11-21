"""The main window: modules, recent runs and hardware state down the side; the open module's pages,
its connection controls and Stop across the top."""

from pathlib import Path
import sys
import time

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QApplication, QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QMainWindow,
                               QMessageBox, QPushButton, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget)

from ..mechanisms import REGISTRY
from .. import trials
from ..storage import import_legacy_tdc001
from . import theme
from .app_settings_page import AppSettingsPage
from .bridge import SessionBridge
from .control_page import ControlPage
from .home_page import HomePage
from .log_page import LogPage
from .modules import BY_KEY, COARSE, HOME, MODULES, PLANNED
from .paths import asset
from .placeholder_page import PlaceholderPage, PlannedBar
from .settings_page import SettingsPage
from .sidebar import HardwareStrip, Sidebar, glyph_icon
from .trials_page import TrialsPage
from .widgets import ElidedLabel, label


SETUP_WORDING = (" Confirm both physical limits and directions have been verified, the stage is secured "
                 "and clear, and you are at the power switch.")
SIMULATED_BANNER = "SIMULATED"
STOP_KEYS = (Qt.Key.Key_Escape, Qt.Key.Key_Space)
STOP_KEY_GRACE_S = 1.5
LEGACY_FILE = "tdc001_bench_settings.json"
MIN_WIDTH = 1000
MIN_WIDTH_WITH_SIDEBAR = 1200       # room for the sidebar beside the top bar's controls


def quiet(message, visible=True):
    pass


class MainWindow(QMainWindow):
    def __init__(self, store, state, *, confirm=None, alert=None):
        super().__init__()
        self.store = store
        self.state = state
        self.confirm = confirm or self.ask
        self.alert = alert or (lambda text: QMessageBox.critical(self, "Stop not confirmed", text))
        self.bridge = SessionBridge(self)
        self.bridge.event.connect(self.on_event)
        self.mechanism = None
        self.ready = False
        self.busy = False
        self.closing = False
        self.setup_confirmed = False
        self.last_reading = None
        self.last_fault = ""
        self.compensation = None
        self.stop_keys_until = 0.0
        self.motion_permitted = False
        self.current_module = HOME.key

        self.setWindowTitle("EDU-AFM")
        if asset("icon.ico").exists():
            self.setWindowIcon(QIcon(str(asset("icon.ico"))))
        self.setMinimumSize(MIN_WIDTH, 700)
        self.resize(*self.opening_size(state["window"]))
        theme.apply(QApplication.instance(), state["theme"])

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        across = QHBoxLayout(root)
        across.setContentsMargins(0, 0, 0, 0)
        across.setSpacing(0)

        # Sidebar: Home and one entry per module, recent trial runs, and the state of the hardware.
        self.sidebar = Sidebar()
        self.sidebar.module_chosen.connect(self.select_module)
        self.sidebar.settings_chosen.connect(self.open_app_settings)
        self.sidebar.problem.connect(self.notify)
        self.home_button = self.sidebar.home_button
        self.module_tabs = self.sidebar.tabs
        across.addWidget(self.sidebar)
        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        across.addLayout(column, 1)

        # Top bar: the sidebar switch, the open module's pages, its connection controls, and Stop.
        header = QFrame()
        header.setObjectName("header")
        bar = QHBoxLayout(header)
        bar.setContentsMargins(8, 0, 14, 0)
        bar.setSpacing(10)
        self.sidebar_toggle = QPushButton()
        self.sidebar_toggle.setProperty("role", "icon")
        self.sidebar_toggle.setIcon(glyph_icon("sidebar"))
        self.sidebar_toggle.setIconSize(QSize(20, 20))
        self.sidebar_toggle.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.sidebar_toggle.clicked.connect(lambda: self.set_sidebar(not self.state["sidebar"]))
        bar.addWidget(self.sidebar_toggle)
        # While the sidebar is hidden, the bar says which module is open.
        self.module_name = label("", name="modulename")
        bar.addWidget(self.module_name)
        self.seg_stack = QStackedWidget()
        self.seg_stack.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        bar.addWidget(self.seg_stack)
        bar.addStretch(1)
        # The hardware strip moves up here while the sidebar is hidden.
        self.top_hardware = HardwareStrip(compact=True)
        self.top_hardware.chosen.connect(self.select_module)
        bar.addWidget(self.top_hardware)
        self.module_bars = QStackedWidget()
        self.module_bars.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        self.bars = {HOME.key: QWidget()}
        coarse_bar = QWidget()
        coarse_row = QHBoxLayout(coarse_bar)
        coarse_row.setContentsMargins(0, 0, 0, 0)
        coarse_row.setSpacing(10)
        coarse_row.addStretch(1)        # the controls keep their own width, at the right
        # The connected device, or a connection in progress. Empty while disconnected: the Connect
        # button, the Position panel and the sidebar already say so. Shortens first in a narrow window.
        self.connection_label = ElidedLabel("")
        self.connection_label.setProperty("role", "muted")
        self.connection_label.hide()
        coarse_row.addWidget(self.connection_label)
        self.banner = QLabel(SIMULATED_BANNER)
        self.banner.setObjectName("banner")
        self.banner.setToolTip("The simulated stage is selected. No hardware is being driven.")
        coarse_row.addWidget(self.banner, 0, Qt.AlignmentFlag.AlignVCenter)
        self.mechanism_picker = QComboBox()
        self.mechanism_picker.setMinimumWidth(160)
        for key, cls in REGISTRY.items():
            self.mechanism_picker.addItem(cls.description.name, key)
        self.mechanism_picker.currentIndexChanged.connect(
            lambda _: self.select_mechanism(self.mechanism_picker.currentData()))
        coarse_row.addWidget(self.mechanism_picker)
        self.connect_button = QPushButton("Connect")
        self.connect_button.setProperty("role", "primary")
        self.connect_button.setMinimumWidth(104)
        self.connect_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)    # never the target of a stray Space
        self.connect_button.clicked.connect(self.toggle_connection)
        coarse_row.addWidget(self.connect_button)
        self.bars[COARSE.key] = coarse_bar
        self.planned_bars = {module.key: PlannedBar(module) for module in PLANNED}
        self.bars.update(self.planned_bars)
        for module in MODULES:
            self.module_bars.addWidget(self.bars[module.key])
        bar.addWidget(self.module_bars)
        # Stop for the coarse stage. On other modules it appears only while a command is running,
        # so a move started on the coarse page can always be stopped from wherever the operator is.
        self.stop_button = QPushButton("■  STOP")
        self.stop_button.setObjectName("stop")
        self.stop_button.setToolTip("Stop the running command (Esc or Space)")
        self.stop_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop)
        bar.addWidget(self.stop_button)
        header.setFixedHeight(52)
        column.addWidget(header)

        content = QVBoxLayout()
        content.setContentsMargins(14, 10, 14, 12)
        content.setSpacing(6)
        self.fault_label = label("", name="fault")
        self.notice_label = label("", name="notice")
        for line in (self.fault_label, self.notice_label):
            line.setWordWrap(True)
            line.hide()
            content.addWidget(line)
        self.modules = QStackedWidget()
        content.addWidget(self.modules, 1)
        column.addLayout(content, 1)

        self.home_page = HomePage(self)
        self.app_settings = AppSettingsPage(self)
        self.control = ControlPage(self)
        self.trials_page = TrialsPage(self)
        self.log_page = LogPage(self)
        self.settings_page = SettingsPage(self)
        self.planned_pages = {module.key: PlaceholderPage(module) for module in PLANNED}
        self.home_nav, self.home_pages = self.add_module(
            (("Overview", self.home_page), ("Settings", self.app_settings)))
        self.nav, self.pages = self.add_module(
            (("Control", self.control), ("Trials", self.trials_page),
             ("Log", self.log_page), ("Settings", self.settings_page)))
        for module in PLANNED:
            self.add_module((("Overview", self.planned_pages[module.key]),))

        QApplication.instance().installEventFilter(self)
        self.offer_legacy_settings()
        key = state["mechanism"] if state["mechanism"] in REGISTRY else next(iter(REGISTRY))
        self.select_mechanism(key)
        self.select_module(state["module"] if state["module"] in BY_KEY else HOME.key)
        self.set_sidebar(state["sidebar"])
        self.refresh_runs()

    def add_module(self, pages):
        """Add one module's page buttons and pages, in the order of MODULES. Returns (button group, page stack)."""
        stack = QStackedWidget()
        items = QWidget()
        row = QHBoxLayout(items)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        group = QButtonGroup(self)
        for index, (name, page) in enumerate(pages):
            button = QPushButton(name)
            button.setProperty("role", "nav")
            button.setCheckable(True)
            button.setChecked(index == 0)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.clicked.connect(lambda _=False, index=index: stack.setCurrentIndex(index))
            group.addButton(button, index)
            row.addWidget(button)
            stack.addWidget(page)
        row.addStretch(1)       # keep the buttons their own width in a module with fewer pages
        self.seg_stack.addWidget(items)
        self.modules.addWidget(stack)
        return group, stack

    # Small helpers --------------------------------------------------------------

    def ask(self, text):
        return QMessageBox.question(
            self, "Confirm bench motion", text,
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel) == QMessageBox.StandardButton.Ok

    def notify(self, text):
        self.notice_label.setText(text)
        self.notice_label.setVisible(bool(text))

    def show_connection(self, text):
        self.connection_label.setText(text)
        self.connection_label.setToolTip(text)
        self.connection_label.setVisible(bool(text))

    def show_fault(self, text):
        self.last_fault = text
        self.fault_label.setText(text)
        self.fault_label.setVisible(bool(text))
        if self.mechanism is not None:
            self.home_page.update_status()

    def save_state(self):
        if not self.store.save(self.state):
            self.notify(f"Could not save settings in {self.store.settings_dir}.")
            return False
        return True

    def save_mechanism(self):
        self.state["mechanisms"][self.mechanism.description.key] = self.mechanism.settings()
        return self.save_state()

    def can_command(self):
        return bool(self.bridge.active and self.ready and not self.busy and not self.closing)

    def refresh(self):
        on_coarse = self.current_module == COARSE.key
        self.stop_button.setVisible(on_coarse or self.busy)
        self.stop_button.setText("■  STOP" if on_coarse else "■  STOP COARSE STAGE")
        self.stop_button.setEnabled(self.busy and self.bridge.active)
        self.banner.setVisible(self.mechanism.description.simulated)
        self.control.update_enabled()
        self.trials_page.update_enabled()
        self.app_settings.update_enabled()
        self.home_page.update_status()
        state, text, _ = self.coarse_status()
        for strip in (self.sidebar.hardware, self.top_hardware):
            strip.show_coarse(self.mechanism.description.name, state, text)

    def coarse_status(self):
        """The coarse stage's state for the Home page: (colour state, short label, detail)."""
        description = self.mechanism.description
        reading = self.last_reading
        if not self.bridge.active:
            if self.last_fault:
                return "bad", "FAULT", self.last_fault
            return "off", "NOT CONNECTED", f"{description.name} selected. Open Coarse approach to connect."
        if reading is None:
            return "off", "CONNECTING", description.name
        detail = (f"{description.name}: {reading.native:,} {description.native_unit} · "
                  f"{reading.mm:,.3f} nominal mm · {reading.reference.value}")
        if self.last_fault or reading.fault:
            return "bad", "FAULT", self.last_fault or reading.fault
        if not self.motion_permitted:
            return "warn", "MOTION LOCKED", detail
        if self.busy or reading.moving:
            return "warn", "MOVING", detail
        if reading.enabled and not (reading.low_limit and reading.high_limit):
            return "good", "READY", detail
        return "warn", "NOT READY", detail

    def set_theme(self, name):
        self.state["theme"] = name
        theme.apply(QApplication.instance(), name)
        self.control.chart.restyle()
        self.control.stage_view.restyle()
        self.home_page.scan_panel.surface_view.restyle()
        self.save_state()

    # Sidebar ----------------------------------------------------------------------

    def set_sidebar(self, shown):
        """Show or hide the sidebar. While hidden, the top bar names the module and carries the hardware strip."""
        self.sidebar.setVisible(shown)
        self.setMinimumWidth(MIN_WIDTH_WITH_SIDEBAR if shown else MIN_WIDTH)
        self.module_name.setVisible(not shown)
        self.top_hardware.setVisible(not shown)
        self.sidebar_toggle.setToolTip("Hide the sidebar" if shown else "Show the sidebar")
        if self.state["sidebar"] != shown:
            self.state["sidebar"] = shown
            self.save_state()

    def refresh_runs(self):
        """List the newest trial files in the sidebar. The trials folder is not created just to look in it."""
        self.sidebar.show_runs(trials.saved_runs(self.store.data_dir(self.state) / "trials"))

    def open_app_settings(self):
        self.select_module(HOME.key)
        self.home_nav.button(1).click()

    # Modules ----------------------------------------------------------------------

    def select_module(self, key):
        """Show a module: its pages, its page buttons and its own controls under the tabs."""
        if key not in BY_KEY:
            return
        index = [module.key for module in MODULES].index(key)
        self.current_module = key
        self.sidebar.show_module(key)
        self.module_name.setText(BY_KEY[key].name)
        self.modules.setCurrentIndex(index)
        self.seg_stack.setCurrentIndex(index)
        self.module_bars.setCurrentIndex(index)
        if self.state["module"] != key:
            self.state["module"] = key
            self.save_state()
        self.refresh()

    # Mechanism ------------------------------------------------------------------

    def offer_legacy_settings(self):
        """Offer the span measured by the earlier bench script, once, if its settings file is nearby."""
        if "tdc001" in self.state["mechanisms"] or "tdc001" not in REGISTRY:
            return
        for folder in (Path(sys.executable).parent, Path.cwd()):
            legacy = import_legacy_tdc001(folder / LEGACY_FILE)
            if legacy is not None:
                if self.confirm(f"Use the jog steps and measured span from {folder / LEGACY_FILE}?"):
                    self.state["mechanisms"]["tdc001"] = REGISTRY["tdc001"].clean_settings(legacy)
                    self.save_state()
                return

    def select_mechanism(self, key):
        if self.bridge.active or key not in REGISTRY:
            return
        index = self.mechanism_picker.findData(key)
        if self.mechanism_picker.currentIndex() != index:
            self.mechanism_picker.blockSignals(True)
            self.mechanism_picker.setCurrentIndex(index)
            self.mechanism_picker.blockSignals(False)
        self.use(REGISTRY[key](self.state["mechanisms"].get(key, {}), quiet))
        if self.state["mechanism"] != key:
            self.state["mechanism"] = key
            self.save_state()

    def use(self, mechanism):
        self.mechanism = mechanism
        self.last_reading = None
        self.compensation = None
        self.control.set_mechanism(mechanism)
        self.trials_page.set_mechanism(mechanism)
        self.trials_page.set_compensation(None)
        self.settings_page.set_mechanism(mechanism)
        self.refresh()

    # Connection -----------------------------------------------------------------

    def toggle_connection(self):
        if self.bridge.active:
            self.connect_button.setEnabled(False)
            self.bridge.close()
            return
        key = self.mechanism_picker.currentData()
        try:
            logs = self.store.logs_dir(self.state)
        except OSError as exc:
            self.show_fault(f"{exc} Choose another data folder in Settings.")
            return
        settings = dict(self.mechanism.settings())
        self.show_fault("")
        self.notify("")
        self.setup_confirmed = False
        self.ready = self.busy = False
        self.connect_button.setEnabled(False)
        self.mechanism_picker.setEnabled(False)
        self.show_connection("Connecting…")
        self.log_page.view.clear()
        self.use(self.bridge.open(lambda log: REGISTRY[key](settings, log), logs))

    def stop(self):
        if self.busy:
            self.stop_button.setEnabled(False)
            self.bridge.stop()

    def request(self, label, command, *, full_travel=False, question=None):
        """Confirm where required, then hand a command to the session. Returns True if it was queued."""
        if not self.can_command():
            return False
        first_motion = not self.setup_confirmed and not self.mechanism.description.simulated
        if full_travel or first_motion:
            text = question or f"{label}?"
            if first_motion:
                text += SETUP_WORDING
            if not self.confirm(text):
                return False
        if not self.can_command() or not self.bridge.submit(label, command):
            return False
        self.setup_confirmed = True
        self.busy = True
        self.notify("")
        self.control.outcome_label.setText(f"{label} · queued")
        self.refresh()
        return True

    # Session events ---------------------------------------------------------------

    def on_event(self, kind, payload):
        if kind == "log":
            self.log_page.append(payload)
        elif kind == "log_path":
            self.log_page.set_path(payload)
        elif kind == "connected":
            self.show_connection(payload.identity)
            self.motion_permitted = payload.motion_permitted
            self.home_page.update_status()
            self.connect_button.setText("Disconnect")
            self.connect_button.setEnabled(True)
            if not payload.motion_permitted:
                self.notify(f"Motion locked. {payload.reason}")
        elif kind == "compensation":
            self.compensation = payload
            self.trials_page.set_compensation(payload)
        elif kind == "reading":
            self.last_reading = payload
            self.control.show_reading(payload)
            self.refresh()
        elif kind == "ready":
            self.ready = payload
            self.refresh()
        elif kind == "started":
            self.control.outcome_label.setText(f"{payload} · running")
        elif kind == "finished":
            label_text, detail, _ = payload
            self.control.outcome_label.setText(f"{label_text} · {detail}")
            self.busy = False
            self.ready = False              # until the session reports ready again
            self.settings_page.refresh_scale()
            self.save_mechanism()
            self.refresh_runs()
            self.refresh()
        elif kind == "fault":
            self.show_fault(payload)
            if "CUT POWER" in payload:
                self.alert(payload)
        elif kind == "closed":
            self.disconnected()

    def disconnected(self):
        self.ready = self.busy = False
        self.motion_permitted = False
        self.last_reading = None
        self.compensation = None
        if self.closing and not self.last_fault.startswith("STOP could not"):
            self.close()
            return
        self.closing = False
        self.show_connection("")
        self.connect_button.setText("Connect")
        self.connect_button.setEnabled(True)
        self.mechanism_picker.setEnabled(True)
        self.control.show_reading(None)
        self.trials_page.set_compensation(None)
        self.refresh()

    # Keys and closing -------------------------------------------------------------

    def eventFilter(self, watched, event):
        """Esc and Space stop a running command from anywhere in the window, text fields included."""
        if (event.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease, QEvent.Type.ShortcutOverride)
                and event.key() in STOP_KEYS and isinstance(watched, QWidget)):
            if self.busy:
                # Popups and other windows of this app count too, not only widgets inside this one.
                if event.type() == QEvent.Type.KeyPress:
                    self.stop_keys_until = time.monotonic() + STOP_KEY_GRACE_S
                    self.stop()
                return True
            if time.monotonic() < self.stop_keys_until:
                return True     # a second tap after stopping must not press whatever now has focus
        return super().eventFilter(watched, event)

    def opening_size(self, saved, room=None):
        """The saved window size, or the default if the saved one would nearly fill the screen.

        A window that large is awkward to move and resize; one that should fill the screen is maximized.
        `room` is the usable screen size as (width, height); it is read from the screen when not given.
        """
        if room is None:
            screen = self.screen() or QApplication.primaryScreen()
            if screen is None:
                return tuple(saved)
            room = screen.availableGeometry().width(), screen.availableGeometry().height()
        if saved[0] <= 0.9 * room[0] and saved[1] <= 0.9 * room[1]:
            return tuple(saved)
        width, height = self.store.defaults()["window"]
        return (max(self.minimumWidth(), min(width, int(0.9 * room[0]))),
                max(self.minimumHeight(), min(height, int(0.9 * room[1]))))

    def show_as_saved(self):
        """Show the window the way it was left: maximized if it was closed maximized."""
        if self.state.get("maximized"):
            self.showMaximized()
        else:
            self.show()

    def closeEvent(self, event):
        if self.bridge.active:
            # Stop and disconnect first; the window closes when the session confirms it has ended.
            event.ignore()
            self.closing = True
            self.show_connection("Stopping and disconnecting…")
            self.refresh()
            self.bridge.close()
            return
        QApplication.instance().removeEventFilter(self)
        # The size the window has when it is not maximized, so it never reopens as a near-full-screen window.
        size = self.normalGeometry().size() if self.isMaximized() else self.size()
        self.state["window"] = [size.width(), size.height()]
        self.state["maximized"] = self.isMaximized()
        self.store.save(self.state)
        event.accept()
