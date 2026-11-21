import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import csv
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import numpy as np

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from coarse_approach.mechanisms import REGISTRY, simulated
from coarse_approach.mechanisms.base import End, Reference
from coarse_approach.mechanisms.simulated import Simulated
from coarse_approach.storage import Store
from coarse_approach.ui.main_window import MainWindow


class BenchLike(Simulated):
    """Stands in for real hardware: not simulated, and reports controller compensation."""
    description = Simulated.description.__class__(**{**Simulated.description.__dict__,
                                                     "key": "benchlike", "name": "Bench-like", "simulated": False})

    def compensation(self):
        return 246


def app():
    return QApplication.instance() or QApplication([])


def wait_for(predicate, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app().processEvents()
        if predicate():
            return True
        time.sleep(0.005)
    return False


class WindowCase(unittest.TestCase):
    speed = 20_000_000          # counts per second: the simulated stage crosses its travel in one tick

    def setUp(self):
        app()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = Store(self.root / "settings", self.root / "data")
        for replacement in (patch.object(simulated, "FULL_SPEED", self.speed),
                            patch.dict(REGISTRY, {"benchlike": BenchLike})):
            replacement.start()
            self.addCleanup(replacement.stop)
        self.prompts = []
        self.answer = True
        self.window = None

    def tearDown(self):
        self.shut(self.window)

    def shut(self, window):
        if window is not None:
            if window is self.window:
                self.window = None      # tearDown must not touch a deleted window
            window.close()
            wait_for(lambda: not window.bridge.active)
            window.close()
            window.deleteLater()        # otherwise every later test restyles and repaints old windows
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            app().processEvents()

    def confirm(self, text):
        self.prompts.append(text)
        return self.answer

    def build(self, mechanism="simulated"):
        window = MainWindow(self.store, self.store.load(), confirm=self.confirm)
        window.select_mechanism(mechanism)
        window.select_module("coarse")
        window.show()
        return window

    def open(self, mechanism="simulated", connect=True):
        self.window = self.build(mechanism)
        if connect:
            self.connect()
        return self.window

    def connect(self):
        self.window.connect_button.click()
        self.assertTrue(wait_for(lambda: self.window.ready), self.window.fault_label.text())

    def idle(self):
        self.assertTrue(wait_for(lambda: self.window.ready and not self.window.busy))

    def home(self):
        self.window.control.home_button.click()
        self.assertTrue(wait_for(lambda: self.window.last_reading is not None
                                 and self.window.last_reading.reference is Reference.BOTH_ENDS))
        self.idle()

    def jog_button(self, sign, index):
        return next(button for button, s, i in self.window.control.jog_buttons if (s, i) == (sign, index))


class ControlTests(WindowCase):
    def test_simulated_banner_visible_only_for_simulated_mechanism(self):
        window = self.open(connect=False)
        self.assertTrue(window.banner.isVisible())
        self.assertIn("SIMULATED", window.banner.text())
        window.select_mechanism("benchlike")
        self.assertFalse(window.banner.isVisible())

    def test_everything_is_disabled_before_connecting(self):
        window = self.open(connect=False)
        self.assertFalse(window.stop_button.isEnabled())
        self.assertFalse(window.control.home_button.isEnabled())
        self.assertFalse(any(button.isEnabled() for button, _, _ in window.control.jog_buttons))

    def test_connect_enables_jog_buttons_and_shows_reading(self):
        window = self.open()
        self.assertTrue(all(button.isEnabled() for button, _, _ in window.control.jog_buttons))
        self.assertEqual(window.control.position_label.text(), "400,000 counts")
        self.assertIn("Unreferenced", window.control.reference_label.text())
        self.assertEqual(window.connect_button.text(), "Disconnect")
        self.assertFalse(window.mechanism_picker.isEnabled())

    def test_jog_changes_position(self):
        window = self.open()
        self.jog_button(1, 2).click()            # +10,000 counts
        self.assertTrue(wait_for(lambda: window.last_reading.native > 409_000))
        self.idle()
        self.assertIn("coordinate reached", window.control.outcome_label.text())

    def test_stop_button_enabled_only_while_command_runs(self):
        with patch.object(simulated, "FULL_SPEED", 20_000):
            window = self.open()
            self.assertFalse(window.stop_button.isEnabled())
            self.jog_button(1, 3).click()        # 50,000 counts at 20,000 counts/s
            self.assertTrue(wait_for(lambda: window.stop_button.isEnabled()))
            self.assertFalse(self.jog_button(1, 0).isEnabled())
            window.stop_button.click()
            self.idle()
            self.assertFalse(window.stop_button.isEnabled())
            self.assertIn("controller confirmed Stop", window.control.outcome_label.text())
            self.assertLess(window.last_reading.native, 440_000)

    def test_escape_and_space_stop_a_running_command_even_from_a_text_field(self):
        for key in (Qt.Key.Key_Escape, Qt.Key.Key_Space):
            with self.subTest(key=key), patch.object(simulated, "FULL_SPEED", 20_000):
                window = self.open()
                window.control.target_entry.setFocus()
                self.jog_button(1, 3).click()
                self.assertTrue(wait_for(lambda: window.busy))
                QTest.keyClick(window.control.target_entry, key)
                self.idle()
                self.assertIn("controller confirmed Stop", window.control.outcome_label.text())
                self.shut(window)

    def test_stop_key_reaches_the_window_from_a_popup_while_busy(self):
        with patch.object(simulated, "FULL_SPEED", 20_000):
            window = self.open()
            self.jog_button(1, 3).click()
            self.assertTrue(wait_for(lambda: window.busy))
            QTest.keyClick(window.app_settings.theme_picker.view(), Qt.Key.Key_Escape)
            self.idle()
            self.assertIn("controller confirmed Stop", window.control.outcome_label.text())

    def test_second_space_after_a_stop_does_not_disconnect(self):
        with patch.object(simulated, "FULL_SPEED", 20_000):
            window = self.open()
            self.jog_button(1, 3).click()
            self.assertTrue(wait_for(lambda: window.busy))
            QTest.keyClick(window, Qt.Key.Key_Space)
            self.idle()
            QTest.keyClick(app().focusWidget() or window, Qt.Key.Key_Space)
            QTest.keyClick(window.connect_button, Qt.Key.Key_Space)
            time.sleep(0.1)
            app().processEvents()
            self.assertTrue(window.bridge.active)
            self.assertEqual(window.connect_button.text(), "Disconnect")

    def test_data_folder_cannot_be_changed_while_a_command_runs(self):
        with patch.object(simulated, "FULL_SPEED", 20_000):
            window = self.open()
            self.assertTrue(window.app_settings.change_button.isEnabled())
            self.jog_button(1, 3).click()
            self.assertTrue(wait_for(lambda: window.busy))
            self.assertFalse(window.app_settings.change_button.isEnabled())
            with patch("coarse_approach.ui.app_settings_page.QFileDialog.getExistingDirectory",
                       side_effect=AssertionError("a modal dialog must not open while moving")):
                window.app_settings.change_folder()
            window.stop_button.click()
            self.idle()

    def test_target_entry_disabled_until_homed_then_moves(self):
        window = self.open()
        self.assertFalse(window.control.target_entry.isEnabled())
        self.home()
        self.assertTrue(window.control.target_entry.isEnabled())
        window.control.target_entry.setText("12.5")
        QTest.keyClick(window.control.target_entry, Qt.Key.Key_Return)
        self.assertTrue(wait_for(lambda: abs(window.last_reading.mm - 12.5) < 0.01))
        self.idle()

    def test_bad_target_shows_error_and_does_not_move(self):
        window = self.open()
        self.home()
        before = window.last_reading.native
        for text in ("", "abc", "12,5", "60"):
            window.control.target_entry.setText(text)
            window.notify("")
            window.control.go_button.click()
            app().processEvents()
            self.assertTrue(window.notice_label.text(), text)
            self.assertFalse(window.busy)
        self.assertEqual(window.last_reading.native, before)

    def test_jog_toward_active_limit_is_disabled(self):
        window = self.open()
        window.control.end_buttons[End.LOW].click()
        self.assertTrue(wait_for(lambda: window.last_reading.low_limit))
        self.idle()
        self.assertFalse(self.jog_button(-1, 0).isEnabled())
        self.assertTrue(self.jog_button(1, 0).isEnabled())
        self.assertFalse(window.control.end_buttons[End.LOW].isEnabled())

    def test_first_motion_prompt_contains_power_switch_wording_once(self):
        window = self.open("benchlike")
        self.jog_button(1, 0).click()
        self.idle()
        self.assertEqual(len(self.prompts), 1)
        self.assertIn("you are at the power switch", self.prompts[0])
        self.jog_button(1, 0).click()
        self.assertTrue(wait_for(lambda: window.control.outcome_label.text().count("coordinate reached")))
        self.idle()
        self.assertEqual(len(self.prompts), 1)

    def test_full_travel_commands_always_ask(self):
        window = self.open()
        self.home()
        window.control.end_buttons[End.LOW].click()
        self.idle()
        self.assertEqual(len(self.prompts), 2)
        self.assertIn("Home both ends?", self.prompts[0])

    def test_cancelled_confirmation_submits_nothing(self):
        window = self.open("benchlike")
        self.answer = False
        self.jog_button(1, 2).click()
        app().processEvents()
        time.sleep(0.2)
        app().processEvents()
        self.assertFalse(window.busy)
        self.assertEqual(window.last_reading.native, 400_000)

    def test_speed_slider_sets_mechanism_speed_and_persists(self):
        window = self.open()
        window.control.speed_slider.setValue(5)
        self.assertEqual(window.mechanism.speed_percent, 50)
        self.assertEqual(window.control.speed_label.text(), "50%")
        self.assertEqual(self.store.load()["mechanisms"]["simulated"]["travel_speed_percent"], 50)

    def test_disconnect_returns_to_idle_state(self):
        window = self.open()
        window.connect_button.click()
        self.assertTrue(wait_for(lambda: not window.bridge.active))
        self.assertEqual(window.connect_button.text(), "Connect")
        self.assertTrue(window.mechanism_picker.isEnabled())
        self.assertFalse(self.jog_button(1, 0).isEnabled())

    def test_close_while_connected_waits_for_closed_event(self):
        window = self.open()
        window.close()
        self.assertTrue(wait_for(lambda: not window.bridge.active))
        self.assertTrue(wait_for(lambda: not window.isVisible()))

    # Review Focus 3
    def test_fault_line_shown_when_data_folder_unwritable(self):
        blocker = self.root / "blocked"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        state = self.store.load()
        state["data_dir"] = str(blocker)
        self.store.save(state)
        window = self.open(connect=False)
        window.connect_button.click()
        self.assertTrue(wait_for(lambda: str(blocker) in window.fault_label.text()))
        self.assertTrue(wait_for(lambda: not window.bridge.active))
        self.assertEqual(window.connect_button.text(), "Connect")
        self.assertTrue(window.connect_button.isEnabled())


class ShellTests(WindowCase):
    def fresh(self):
        self.window = MainWindow(self.store, self.store.load(), confirm=self.confirm)
        self.window.show()
        return self.window

    # Modules ------------------------------------------------------------------

    def test_starts_on_the_home_page(self):
        window = self.fresh()
        self.assertEqual(window.current_module, "home")
        self.assertTrue(window.home_page.isVisible())
        self.assertFalse(any(tab.isChecked() for tab in window.module_tabs.values()))

    def test_module_tabs_list_the_modules_but_not_home(self):
        window = self.fresh()
        self.assertEqual(list(window.module_tabs), ["coarse", "nanopositioner", "demodulator", "cantilever"])
        self.assertEqual([tab.text().strip() for tab in window.module_tabs.values()],
                         ["Coarse approach", "Nanopositioner", "Demodulator", "Cantilever readout"])
        self.assertTrue(all(tab.isVisible() for tab in window.module_tabs.values()))
        self.assertEqual(window.module_tabs["coarse"].property("planned"), "false")
        for key in ("nanopositioner", "demodulator", "cantilever"):
            self.assertEqual(window.module_tabs[key].property("planned"), "true")
            self.assertIn("Planned", window.module_tabs[key].toolTip())

    def test_module_tab_switches_module_and_shows_which_is_open(self):
        window = self.fresh()
        window.module_tabs["coarse"].click()
        self.assertEqual(window.current_module, "coarse")
        self.assertTrue(window.control.isVisible())
        self.assertFalse(window.home_page.isVisible())
        self.assertEqual([key for key, tab in window.module_tabs.items() if tab.isChecked()], ["coarse"])
        window.module_tabs["demodulator"].click()
        self.assertEqual([key for key, tab in window.module_tabs.items() if tab.isChecked()], ["demodulator"])
        window.home_button.click()
        self.assertFalse(any(tab.isChecked() for tab in window.module_tabs.values()))

    def test_logo_is_the_home_button(self):
        window = self.fresh()
        window.select_module("coarse")
        window.home_button.click()
        self.assertEqual(window.current_module, "home")
        self.assertTrue(window.home_page.isVisible())

    def test_home_tile_opens_its_module(self):
        window = self.fresh()
        window.home_page.open_buttons["coarse"].click()
        self.assertEqual(window.current_module, "coarse")

    def test_module_choice_persists(self):
        window = self.fresh()
        window.select_module("coarse")
        self.shut(window)
        self.assertEqual(self.fresh().current_module, "coarse")

    # Status at the top belongs to its module ------------------------------------

    def test_coarse_status_shows_only_on_the_coarse_module(self):
        window = self.fresh()
        coarse_only = (window.connect_button, window.mechanism_picker, window.banner)
        for key in ("home", "nanopositioner", "demodulator", "cantilever"):
            window.select_module(key)
            for widget in coarse_only:
                self.assertFalse(widget.isVisible(), key)
            self.assertFalse(window.stop_button.isVisible(), key)
        window.select_module("coarse")
        for widget in coarse_only:
            self.assertTrue(widget.isVisible())
        self.assertTrue(window.stop_button.isVisible())

    def test_stop_follows_a_running_command_to_every_module(self):
        with patch.object(simulated, "FULL_SPEED", 20_000):
            window = self.fresh()
            window.select_module("coarse")
            self.window = window
            self.connect()
            self.jog_button(1, 3).click()
            self.assertTrue(wait_for(lambda: window.busy))
            for key in ("home", "demodulator"):
                window.select_module(key)
                self.assertTrue(window.stop_button.isVisible(), key)
                self.assertTrue(window.stop_button.isEnabled(), key)
                self.assertIn("COARSE", window.stop_button.text())
            window.stop_button.click()
            self.idle()
            self.assertFalse(window.stop_button.isVisible())
            self.assertIn("controller confirmed Stop", window.control.outcome_label.text())

    def test_planned_modules_have_their_own_connect_and_stop_controls_disabled(self):
        window = self.fresh()
        expected = {"nanopositioner": "Zero outputs", "demodulator": "Stop acquisition", "cantilever": None}
        for key, stop_text in expected.items():
            window.select_module(key)
            bar = window.planned_bars[key]
            self.assertTrue(bar.isVisible())
            self.assertTrue(bar.connect_button.isVisible())
            self.assertFalse(bar.connect_button.isEnabled())
            self.assertIn("not built", bar.connect_button.toolTip())
            if stop_text is None:
                self.assertIsNone(bar.stop_button)
            else:
                self.assertEqual(bar.stop_button.text(), stop_text)
                self.assertFalse(bar.stop_button.isEnabled())

    def test_planned_module_page_says_not_built_and_how_it_would_connect(self):
        window = self.fresh()
        for key in ("nanopositioner", "demodulator", "cantilever"):
            window.select_module(key)
            page = window.planned_pages[key]
            self.assertTrue(page.isVisible())
            self.assertIn("not built yet", page.status.text())
            self.assertTrue(page.connection.text())
            self.assertTrue(page.planned_items)
            self.assertFalse(any(character.isdigit() for item in page.planned_items for character in item))
        self.assertNotIn("photodetector", window.planned_pages["cantilever"].connection.text().lower())

    # Sidebar ---------------------------------------------------------------------

    def test_each_module_has_its_own_page_buttons_under_the_tabs(self):
        window = self.fresh()
        self.assertEqual([button.text() for button in window.home_nav.buttons()], ["Overview", "Settings"])
        self.assertEqual([button.text() for button in window.nav.buttons()], ["Control", "Trials", "Log", "Settings"])
        self.assertTrue(all(button.isVisible() for button in window.home_nav.buttons()))
        self.assertFalse(any(button.isVisible() for button in window.nav.buttons()))
        window.home_nav.buttons()[1].click()
        self.assertTrue(window.app_settings.isVisible())
        window.select_module("coarse")
        self.assertTrue(all(button.isVisible() for button in window.nav.buttons()))
        self.assertTrue(window.control.isVisible())
        self.assertFalse(window.app_settings.isVisible())
        window.nav.buttons()[1].click()
        self.assertTrue(window.trials_page.isVisible())

    def test_modules_are_listed_down_the_sidebar(self):
        window = self.fresh()
        self.assertTrue(window.sidebar.isVisible())
        tops = [tab.mapTo(window, tab.rect().topLeft()).y() for tab in window.module_tabs.values()]
        self.assertEqual(tops, sorted(set(tops)))            # one under another
        self.assertTrue(window.sidebar.home_tab.isChecked())
        window.sidebar.home_tab.click()
        self.assertEqual(window.current_module, "home")
        window.select_module("coarse")
        self.assertFalse(window.sidebar.home_tab.isChecked())

    def test_sidebar_can_be_hidden_and_the_choice_is_kept(self):
        window = self.fresh()
        window.select_module("coarse")
        self.assertFalse(window.top_hardware.isVisible())
        self.assertFalse(window.module_name.isVisible())
        window.sidebar_toggle.click()
        self.assertFalse(window.sidebar.isVisible())
        self.assertTrue(window.top_hardware.isVisible())     # the hardware state moves to the top bar
        self.assertTrue(window.module_name.isVisible())
        self.assertEqual(window.module_name.text(), "Coarse approach")
        self.assertIs(self.store.load()["sidebar"], False)
        self.shut(window)
        window = self.fresh()
        self.assertFalse(window.sidebar.isVisible())
        window.sidebar_toggle.click()
        self.assertTrue(window.sidebar.isVisible())
        self.assertIs(self.store.load()["sidebar"], True)

    def test_window_is_wider_at_its_narrowest_while_the_sidebar_shows(self):
        window = self.fresh()
        with_sidebar = window.minimumWidth()
        window.sidebar_toggle.click()
        self.assertLess(window.minimumWidth(), with_sidebar)

    def test_sidebar_settings_opens_the_app_settings(self):
        window = self.fresh()
        window.select_module("coarse")
        window.sidebar.settings_button.click()
        self.assertEqual(window.current_module, "home")
        self.assertTrue(window.app_settings.isVisible())

    def test_hardware_strip_shows_each_module_and_follows_the_coarse_stage(self):
        window = self.fresh()
        window.select_module("coarse")
        self.window = window
        for strip in (window.sidebar.hardware, window.top_hardware):
            self.assertEqual(list(strip.tiles), ["coarse", "nanopositioner", "demodulator", "cantilever"])
            self.assertEqual(strip.tiles["coarse"].state, "off")
            self.assertEqual(strip.tiles["coarse"].status_text, "NOT CONNECTED")
            for key in ("nanopositioner", "demodulator", "cantilever"):
                self.assertEqual(strip.tiles[key].status_text, "NOT BUILT")
        self.assertEqual(window.sidebar.hardware.name.text(), "Simulated stage")
        self.connect()
        self.assertTrue(wait_for(lambda: window.sidebar.hardware.tiles["coarse"].state == "good"))
        self.assertEqual(window.top_hardware.tiles["coarse"].status_text, "READY")
        self.assertEqual(window.sidebar.hardware.state_label.text(), "READY")
        window.sidebar.hardware.tiles["demodulator"].click()
        self.assertEqual(window.current_module, "demodulator")

    def test_top_bar_does_not_repeat_that_nothing_is_connected(self):
        window = self.fresh()
        window.select_module("coarse")
        self.window = window
        self.assertFalse(window.connection_label.isVisible())
        self.connect()
        self.assertTrue(window.connection_label.isVisible())     # now it names the connected device
        self.assertTrue(window.connection_label.text())
        window.connect_button.click()
        self.assertTrue(wait_for(lambda: not window.bridge.active))
        self.assertFalse(window.connection_label.isVisible())

    def test_recent_runs_list_saved_trial_files_newest_first(self):
        folder = self.root / "data" / "trials"
        folder.mkdir(parents=True)
        names = {"trials_SIMULATED_reversal_20261120T103000Z": (4, 4),
                 "trials_BENCH-1_repeat_same_direction_20261119T221500Z": (3, 2),
                 "notes": (1, 1)}
        for name, (rows, valid) in names.items():
            with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow(["trial_id", "valid"])
                writer.writerows([index + 1, 1 if index < valid else 0] for index in range(rows))
        window = self.fresh()
        texts = [button.text() for button in window.sidebar.run_buttons]
        self.assertEqual(len(texts), 2)                      # the file that is not a trial run is left out
        self.assertIn("Reversal · 4 trials", texts[0])
        self.assertIn("SIMULATED", texts[0])
        self.assertIn("Same direction · 2 of 3 valid", texts[1])
        self.assertIn("BENCH-1", texts[1])
        self.assertFalse(window.sidebar.no_runs.isVisible())
        with patch("coarse_approach.ui.sidebar.os.startfile", create=True) as opened:
            window.sidebar.run_buttons[0].click()
        opened.assert_called_once_with(folder / "trials_SIMULATED_reversal_20261120T103000Z.csv")

    def test_recent_runs_say_so_when_there_are_none_and_do_not_create_the_folder(self):
        window = self.fresh()
        self.assertEqual(window.sidebar.run_buttons, [])
        self.assertTrue(window.sidebar.no_runs.isVisible())
        self.assertFalse((self.root / "data" / "trials").exists())

    def test_page_buttons_connection_controls_and_stop_share_the_top_bar(self):
        window = self.fresh()
        window.select_module("coarse")
        app().processEvents()
        tops = {button.mapTo(window, button.rect().topLeft()).y() for button in window.nav.buttons()}
        self.assertEqual(len(tops), 1)
        bar_bottom = window.sidebar_toggle.parentWidget().height()
        for widget in (*window.nav.buttons(), window.connect_button, window.mechanism_picker, window.stop_button):
            top = widget.mapTo(window, widget.rect().topLeft()).y()
            self.assertGreaterEqual(top, 0)
            self.assertLess(top + widget.height(), bar_bottom + 1)
        # The controls are to the right of the page buttons, with Stop last.
        nav_right = max(button.mapTo(window, button.rect().topRight()).x() for button in window.nav.buttons())
        connect_left = window.connect_button.mapTo(window, window.connect_button.rect().topLeft()).x()
        stop_left = window.stop_button.mapTo(window, window.stop_button.rect().topLeft()).x()
        self.assertLess(nav_right, connect_left)
        self.assertLess(connect_left, stop_left)

    def test_theme_and_data_folder_live_in_home_settings_not_coarse_settings(self):
        window = self.fresh()
        self.assertFalse(hasattr(window.settings_page, "theme_picker"))
        self.assertFalse(hasattr(window.settings_page, "change_button"))
        window.app_settings.theme_picker.setCurrentText("Light")
        self.assertEqual(self.store.load()["theme"], "light")
        self.assertEqual(window.app_settings.data_label.text(), str(self.root / "data"))

    # Home status ------------------------------------------------------------------

    def test_home_shows_each_component_status(self):
        window = self.fresh()
        chips = window.home_page.status_chips
        self.assertEqual(chips["coarse"].text(), "NOT CONNECTED")
        for key in ("nanopositioner", "demodulator", "cantilever"):
            self.assertEqual(chips[key].text(), "NOT BUILT")
        self.assertIn("0 of 4", window.home_page.summary.text())
        self.assertTrue(window.home_page.simulated_chip.isVisibleTo(window.home_page))

    def test_home_status_follows_the_coarse_stage(self):
        with patch.object(simulated, "FULL_SPEED", 20_000):
            window = self.fresh()
            chip = window.home_page.status_chips["coarse"]
            window.select_module("coarse")
            self.window = window
            self.connect()
            window.select_module("home")
            self.assertTrue(wait_for(lambda: chip.text() == "READY"))
            self.assertIn("400,000 counts", window.home_page.status_labels["coarse"].text())
            self.assertIn("1 of 4", window.home_page.summary.text())
            window.select_module("coarse")
            self.jog_button(1, 3).click()
            self.assertTrue(wait_for(lambda: chip.text() == "MOVING"))
            window.stop_button.click()
            self.idle()
            self.assertTrue(wait_for(lambda: chip.text() == "READY"))
            window.connect_button.click()
            self.assertTrue(wait_for(lambda: chip.text() == "NOT CONNECTED"))

    def test_home_shows_a_fault_after_the_session_fails(self):
        blocker = self.root / "blocked"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        state = self.store.load()
        state["data_dir"] = str(blocker)
        self.store.save(state)
        window = self.fresh()
        window.select_module("coarse")
        window.connect_button.click()
        self.assertTrue(wait_for(lambda: window.home_page.status_chips["coarse"].text() == "FAULT"))
        self.assertIn(str(blocker), window.home_page.status_labels["coarse"].text())


class ChartTests(WindowCase):
    def test_chart_is_titled_position_history_and_defaults_to_five_minutes(self):
        window = self.open(connect=False)
        self.assertEqual(window.control.chart_title.text(), "Position history")
        self.assertEqual(window.control.chart.window_minutes, 5)
        self.assertEqual(window.control.chart_range.currentText(), "5 min")
        self.assertEqual([window.control.chart_range.itemData(i) for i in range(3)], [1, 5, 15])

    def test_chart_range_can_be_changed_and_persists(self):
        window = self.open(connect=False)
        window.control.chart_range.setCurrentIndex(2)
        self.assertEqual(window.control.chart.window_minutes, 15)
        self.assertEqual(self.store.load()["chart"]["minutes"], 15)
        self.shut(window)
        self.window = again = self.build()
        self.assertEqual(again.control.chart.window_minutes, 15)

    def test_chart_can_be_hidden_and_shown_and_persists(self):
        window = self.open(connect=False)
        control = window.control
        self.assertTrue(control.chart.isVisibleTo(control))
        self.assertEqual(control.chart_toggle.text(), "Hide")
        control.chart_toggle.click()
        self.assertFalse(control.chart.isVisibleTo(control))
        self.assertEqual(control.chart_toggle.text(), "Show")
        self.assertFalse(self.store.load()["chart"]["visible"])
        self.shut(window)
        self.window = again = self.build()
        self.assertFalse(again.control.chart.isVisibleTo(again.control))
        again.control.chart_toggle.click()
        self.assertTrue(again.control.chart.isVisibleTo(again.control))

    def test_chart_keeps_samples_for_its_longest_window(self):
        from coarse_approach.ui import widgets
        window = self.open(connect=False)
        chart = window.control.chart
        for stamp in (0, 200, 290, 1000):
            with patch.object(widgets.time, "monotonic", return_value=float(stamp)):
                chart.add(1.0)
            if stamp == 290:
                self.assertEqual(len(chart.samples), 3)     # a 60 s window would have dropped two
        self.assertEqual([stamp for stamp, _ in chart.samples], [200.0, 290.0, 1000.0])   # 15 min kept

    def test_hidden_chart_still_records(self):
        window = self.open(connect=False)
        window.control.chart_toggle.click()
        window.control.chart.add(2.0)
        self.assertEqual(len(window.control.chart.samples), 1)


class WindowSizeTests(WindowCase):
    def test_closing_while_maximized_keeps_the_normal_size_and_remembers_maximized(self):
        window = self.open(connect=False)
        window.resize(1230, 760)
        app().processEvents()
        window.showMaximized()
        app().processEvents()
        self.shut(window)
        saved = self.store.load()
        self.assertEqual(saved["window"], [1230, 760])
        self.assertTrue(saved["maximized"])

    def test_closing_a_normal_window_saves_its_size_and_not_maximized(self):
        window = self.open(connect=False)
        window.resize(1230, 760)
        app().processEvents()
        self.shut(window)
        saved = self.store.load()
        self.assertEqual(saved["window"], [1230, 760])
        self.assertFalse(saved["maximized"])

    def test_a_saved_size_that_nearly_fills_the_screen_opens_at_the_default_instead(self):
        window = self.open(connect=False)
        self.assertEqual(window.opening_size([1917, 1000], room=(1920, 1040)), (1280, 800))
        self.assertEqual(window.opening_size([1150, 760], room=(1920, 1040)), (1150, 760))
        # On a small screen the default is cut down to fit, but never below the window's minimum size.
        self.assertEqual(window.opening_size([1366, 700], room=(1366, 728)), (1229, 700))


class LayoutTests(WindowCase):
    def spans(self, widget, parent):
        origin = widget.mapTo(parent, widget.rect().topLeft())
        return origin.x(), origin.x() + widget.width(), origin.y(), origin.y() + widget.height()

    def test_control_page_has_two_columns_with_the_stage_model_on_the_left(self):
        window = self.open(connect=False)
        app().processEvents()
        control = window.control
        view = self.spans(control.view_card, control)
        chart = self.spans(control.chart_card, control)
        status = self.spans(control.status_card, control)
        jog = self.spans(control.motion_card, control)
        self.assertLess(view[1], status[0])             # stage model left of status
        self.assertLess(chart[1], jog[0])
        self.assertLess(view[3], chart[2] + 1)          # history under the stage model
        self.assertLess(status[3], jog[2] + 1)          # jog under status
        self.assertGreater(view[1] - view[0], status[1] - status[0])    # the left column is the wider one
        self.assertIs(control.view_card, control.stage_panel)
        self.assertFalse(hasattr(control, "scan_button"))       # the scan view lives on Home

    def test_stage_model_is_labelled_a_model_and_follows_the_reading(self):
        window = self.open(connect=False)
        panel = window.control.stage_panel
        view = panel.stage_view
        self.assertTrue(view.available)
        self.assertIn("not a camera", panel.caption.text())
        self.assertIn("no reading", panel.caption.text())
        self.assertIsNone(view.fraction)
        self.connect()
        self.assertTrue(wait_for(lambda: view.fraction is not None))
        travel = window.mechanism.description.travel_mm
        self.assertAlmostEqual(view.fraction, window.last_reading.mm / travel, places=6)
        self.assertIn(f"{view.fraction:.0%} of travel", panel.caption.text())
        self.assertIn("not a camera", panel.caption.text())
        before = view.rise
        self.jog_button(1, 3).click()                           # toward the bottom: the carriage comes down
        self.idle()
        self.assertTrue(wait_for(lambda: view.rise < before))
        window.connect_button.click()
        self.assertTrue(wait_for(lambda: not window.bridge.active))
        self.assertIsNone(view.fraction)                        # back to grey at mid travel once disconnected

    def test_stage_model_carriage_is_highest_at_the_top_end_and_stays_within_the_model(self):
        from coarse_approach.ui import stage_view
        self.assertEqual(stage_view.carriage_rise(0.0), stage_view.MODEL_TRAVEL_MM)
        self.assertEqual(stage_view.carriage_rise(1.0), 0.0)
        self.assertEqual(stage_view.carriage_rise(-3), stage_view.MODEL_TRAVEL_MM)
        self.assertEqual(stage_view.carriage_rise(7), 0.0)

    def test_stage_model_says_so_when_its_file_is_missing(self):
        from coarse_approach.ui import stage_view
        self.assertIsNone(stage_view.load_model(self.root / "nothing.npz"))
        with patch.object(stage_view, "asset", lambda name: self.root / name):
            panel = stage_view.StagePanel()
        self.assertFalse(panel.stage_view.available)
        self.assertEqual(panel.stack.currentIndex(), 1)
        panel.show_reading(None, 50)                            # still safe to feed readings
        panel.deleteLater()

    def test_home_has_the_3d_view_beside_the_status_of_each_component(self):
        window = self.open(connect=False)
        window.select_module("home")
        app().processEvents()
        home = window.home_page
        scan = self.spans(home.scan_panel, home)
        self.assertIn("No scan", home.scan_panel.view_label.text())
        for key, chip in home.status_chips.items():
            self.assertLess(scan[1], self.spans(chip, home)[0], key)    # the 3D view is on the left

    def test_3d_view_is_empty_until_a_simulated_scan_is_run_and_says_it_is_simulated(self):
        window = self.open(connect=False)
        control = window.home_page.scan_panel
        self.assertIsNot(control.view_stack.currentWidget(), control.surface_view)
        self.assertIn("Simulated", control.view_caption.text())
        control.scan_timer.setInterval(0)
        control.scan_button.click()
        self.assertEqual(control.scan_button.text(), "Stop scan")
        self.assertTrue(wait_for(lambda: control.scan.done))
        self.assertIs(control.view_stack.currentWidget(), control.surface_view)
        self.assertEqual(control.surface_view.heights.shape, (128, 128))
        self.assertFalse(np.isnan(control.surface_view.heights).any())
        self.assertEqual(control.scan_button.text(), "Run scan")
        self.assertIn("complete", control.view_caption.text())
        self.assertIn("Simulated", control.view_caption.text())

    def test_simulated_scan_can_be_stopped_part_way_and_run_again(self):
        window = self.open(connect=False)
        control = window.home_page.scan_panel
        control.scan_button.click()
        self.assertTrue(wait_for(lambda: control.scan.next_line >= 3))
        control.scan_button.click()
        self.assertFalse(control.scan_timer.isActive())
        stopped_at = control.scan.next_line
        self.assertLess(stopped_at, control.scan.lines)
        self.assertTrue(np.isnan(control.surface_view.heights[-1]).all())      # the far lines were never scanned
        self.assertIn("stopped", control.view_caption.text())
        control.scan_timer.setInterval(0)
        control.scan_button.click()
        self.assertTrue(wait_for(lambda: control.scan.done))

    def test_running_a_simulated_scan_does_not_command_the_stage(self):
        window = self.open()
        before = window.last_reading.native
        window.home_page.scan_panel.scan_timer.setInterval(0)
        window.home_page.scan_panel.scan_button.click()
        self.assertTrue(wait_for(lambda: window.home_page.scan_panel.scan.done))
        self.idle()
        self.assertEqual(window.last_reading.native, before)

    def test_jog_dial_has_top_half_above_home_and_bigger_steps_further_out(self):
        window = self.open(connect=False)
        app().processEvents()
        control = window.control
        dial = control.dial
        boxes = {region: outline.boundingRect() for region, outline, _, _ in dial.regions()}
        home = boxes[control.home_button]
        up = [boxes[self.jog_button(-1, index)] for index in range(4)]
        down = [boxes[self.jog_button(1, index)] for index in range(4)]
        self.assertTrue(all(box.bottom() <= home.center().y() for box in up))      # toward-top half above
        self.assertTrue(all(box.top() >= home.center().y() for box in down))       # toward-bottom half below
        for half in (up, down):                                                    # larger steps on wider bands
            widths = [box.width() for box in half]
            self.assertEqual(widths, sorted(widths))
            self.assertGreater(widths[0], home.width())
        for index in range(4):                                                     # the halves mirror each other
            self.assertAlmostEqual(up[index].width(), down[index].width(), delta=1)
            self.assertAlmostEqual(home.center().y() - up[index].top(), down[index].bottom() - home.center().y(),
                                   delta=1)
        # The end buttons sit beside the dial: to the top end above, to the bottom end below.
        card = control.motion_card
        low, high = self.spans(control.end_buttons[End.LOW], card), self.spans(control.end_buttons[End.HIGH], card)
        self.assertGreaterEqual(low[0], self.spans(dial, card)[1])
        self.assertEqual(low[1] - low[0], high[1] - high[0])
        self.assertLess(low[3], high[2])

    def test_clicking_a_dial_band_jogs_and_clicking_outside_the_wheel_does_not(self):
        window = self.open()
        dial = window.control.dial
        start = window.last_reading.native
        _, _, middle, _ = next(entry for entry in dial.regions() if entry[0] is self.jog_button(1, 2))
        QTest.mouseClick(dial, Qt.MouseButton.LeftButton, pos=middle.toPoint())
        self.assertTrue(wait_for(lambda: window.last_reading.native > start + 9_000))
        self.idle()
        self.assertIsNone(dial.region_at(dial.rect().topLeft()))

    def test_jog_card_fills_the_column_so_no_space_is_left_under_the_target(self):
        window = self.open(connect=False)
        window.resize(1500, 1000)
        app().processEvents()
        control = window.control
        self.assertGreaterEqual(self.spans(control.target_card, control)[3], control.height() - 2)

    def test_travel_bar_is_vertical_beside_the_jog_controls(self):
        window = self.open(connect=False)
        app().processEvents()
        bar = window.control.travel_bar
        self.assertGreater(bar.height(), 3 * bar.width())
        bar_span = self.spans(bar, window.control.motion_card)
        self.assertLess(bar_span[1], self.spans(window.control.dial, window.control.motion_card)[0])

    def test_reading_shows_millimetres_large_and_counts_beside_it(self):
        window = self.open()
        control = window.control
        self.assertEqual(control.position_label.text(), "400,000 counts")
        self.assertEqual(control.mm_label.text(), "20.000")
        self.assertEqual(control.mm_unit.text(), "nominal mm")
        self.assertGreater(control.mm_label.font().pointSizeF(), control.position_label.font().pointSizeF())

    def test_jog_bands_show_the_signed_distance(self):
        self.open(connect=False)
        self.assertEqual(self.jog_button(1, 0).text(), "+0.025")
        self.assertEqual(self.jog_button(-1, 0).text(), "-0.025")

    def test_readout_digits_use_the_instrument_font(self):
        from coarse_approach.ui import theme
        self.open(connect=False)
        sheet = app().styleSheet()
        self.assertIn("Consolas", sheet)
        self.assertNotIn("Cascadia", sheet)
        self.assertEqual(theme.FONT_FAMILY, "Segoe UI")

    def test_themes_are_neutral_grey_with_one_pink(self):
        from coarse_approach.ui import theme

        def channels(colour):
            return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]

        for name, palette in theme.PALETTES.items():
            for key in ("bg", "surface", "raised", "border"):
                red, green, blue = channels(palette[key])
                self.assertLess(max(red, green, blue) - min(red, green, blue), 14, f"{name} {key} is not neutral")
            for key in ("fill", "accent"):
                red, green, blue = channels(palette[key])
                self.assertGreater(red, blue + 30, f"{name} {key} is not pink")
                self.assertGreater(blue, green + 40, f"{name} {key} is not pink")
            # "Ready" keeps its own green, so it cannot be mistaken for the red of a fault.
            red, green, blue = channels(palette["good"])
            self.assertGreater(green, red + 60, name)
            self.assertGreater(green, blue + 40, name)
        sheet = app().styleSheet()
        self.assertNotIn("#22c66a", sheet)      # no green left on the tabs
        self.assertEqual(theme.PALETTES["dark"]["chrome"], theme.PALETTES["light"]["chrome"])   # one dark top bar


class SettingsTests(WindowCase):
    def test_invalid_jog_steps_show_error_and_keep_old_values(self):
        window = self.open(connect=False)
        page = window.settings_page
        for entry, text in zip(page.step_entries, ("500", "400", "x", "9")):
            entry.setText(text)
        page.save_steps_button.click()
        self.assertIn("four increasing", window.notice_label.text())
        self.assertEqual(window.mechanism.jog_steps(), (500, 2500, 10_000, 50_000))

    def test_valid_jog_steps_relabel_buttons_and_persist(self):
        window = self.open(connect=False)
        for entry, text in zip(window.settings_page.step_entries, ("200", "400", "800", "1600")):
            entry.setText(text)
        window.settings_page.save_steps_button.click()
        self.assertEqual(window.mechanism.jog_steps(), (200, 400, 800, 1600))
        self.assertIn("0.010", self.jog_button(1, 0).text())
        self.assertEqual(self.store.load()["mechanisms"]["simulated"]["jog_counts"], [200, 400, 800, 1600])

    def test_settings_persist_across_windows(self):
        window = self.open(connect=False)
        window.app_settings.theme_picker.setCurrentText("Light")
        for entry, text in zip(window.settings_page.step_entries, ("200", "400", "800", "1600")):
            entry.setText(text)
        window.settings_page.save_steps_button.click()
        self.shut(window)
        self.window = again = self.build(self.store.load()["mechanism"])
        self.assertEqual(again.app_settings.theme_picker.currentText(), "Light")
        self.assertEqual(again.mechanism.jog_steps(), (200, 400, 800, 1600))
        self.assertEqual(again.mechanism_picker.currentData(), "simulated")

    def test_log_page_shows_session_lines(self):
        window = self.open()
        self.assertTrue(wait_for(lambda: "Simulated stage connected" in window.log_page.view.toPlainText()))
        self.assertTrue(window.log_page.open_button.isEnabled())


class TrialsPageTests(WindowCase):
    def fill(self, **values):
        page = self.window.trials_page
        defaults = dict(target="25", backoff="1", repeats="3", dwell="0", mechanism_id="MTS50", payload="", notes="")
        defaults.update(values)
        for name, text in defaults.items():
            getattr(page, name).setText(text)
        return page

    def csv_files(self):
        return sorted((self.root / "data" / "trials").glob("*.csv"))

    def test_trials_page_disabled_until_homed(self):
        window = self.open()
        page = window.trials_page
        self.assertFalse(page.start_button.isEnabled())
        self.assertIn("Home both ends", page.hint.text())
        self.home()
        self.assertTrue(page.start_button.isEnabled())

    def test_short_run_fills_table_and_writes_csv(self):
        self.open()
        self.home()
        page = self.fill()
        page.start_button.click()
        self.assertTrue(wait_for(lambda: page.table.rowCount() == 3 and not self.window.busy, 20))
        files = self.csv_files()
        self.assertEqual(len(files), 1)
        self.assertIn("SIMULATED", files[0].name)
        with files[0].open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual([row["valid"] for row in rows], ["1", "1", "1"])
        self.assertIn("Trial 3 of 3", page.progress.text())
        self.assertIn("n = 3", page.summary.text())
        self.assertIn("3 trials recorded", self.window.control.outcome_label.text())
        self.assertTrue(any("trials?" in prompt for prompt in self.prompts))

    def test_stop_mid_run_keeps_rows_and_reenables_start(self):
        self.open()
        self.home()
        page = self.fill(repeats="50", dwell="0.3")
        page.start_button.click()
        self.assertTrue(wait_for(lambda: page.table.rowCount() >= 2, 20))
        self.assertFalse(page.start_button.isEnabled())
        self.window.stop_button.click()
        self.idle()
        self.assertTrue(page.start_button.isEnabled())
        with self.csv_files()[0].open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertGreaterEqual(len(rows), 3)
        self.assertEqual(rows[-1]["valid"], "0")
        self.assertEqual(rows[0]["valid"], "1")

    def test_compensation_choice_hidden_for_simulator_and_shown_with_note_otherwise(self):
        window = self.open()
        self.assertFalse(window.trials_page.compensation_choice.isVisibleTo(window.trials_page))
        self.shut(window)
        window = self.open("benchlike")
        self.home()
        page = window.trials_page
        self.assertTrue(page.compensation_choice.isVisibleTo(page))
        self.assertEqual(page.compensation_choice.currentText(), "Leave as found")
        self.assertIn("246 counts", page.compensation_note.text())

    def test_real_mechanism_requires_an_id(self):
        self.open("benchlike")
        self.home()
        page = self.fill(mechanism_id="")
        page.start_button.click()
        app().processEvents()
        self.assertIn("mechanism ID", self.window.notice_label.text())
        self.assertEqual(self.csv_files(), [])

    # Review Focus 5
    def test_empty_or_comma_decimal_target_shows_error_and_submits_nothing(self):
        self.open()
        self.home()
        for text in ("", "12,5", "abc"):
            page = self.fill(target=text)
            self.window.notify("")
            page.start_button.click()
            app().processEvents()
            self.assertTrue(self.window.notice_label.text(), text)
            self.assertFalse(self.window.busy)
        self.assertEqual(self.csv_files(), [])

    def test_backoff_outside_travel_and_bad_repeats_show_error_and_submit_nothing(self):
        self.open()
        self.home()
        for values in (dict(target="0.5", backoff="1"), dict(repeats="0"), dict(repeats="2.5")):
            page = self.fill(**values)
            self.window.notify("")
            page.start_button.click()
            app().processEvents()
            self.assertTrue(self.window.notice_label.text(), values)
        self.assertEqual(self.csv_files(), [])

    def test_second_start_while_running_is_ignored(self):
        self.open()
        self.home()
        page = self.fill(repeats="3", dwell="0.2")
        page.start_button.click()
        page.start_button.click()
        page.start()
        self.assertTrue(wait_for(lambda: page.table.rowCount() == 3 and not self.window.busy, 20))
        self.assertEqual(len(self.csv_files()), 1)

    def test_field_values_are_remembered(self):
        self.open()
        self.home()
        page = self.fill(target="31.5", repeats="2", notes="remember me")
        page.start_button.click()
        self.assertTrue(wait_for(lambda: page.table.rowCount() == 2 and not self.window.busy, 20))
        self.shut(self.window)
        self.window = again = self.build()
        self.assertEqual(again.trials_page.target.text(), "31.5")
        self.assertEqual(again.trials_page.notes.text(), "remember me")


if __name__ == "__main__":
    unittest.main()
