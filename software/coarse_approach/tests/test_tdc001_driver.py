import unittest
from unittest.mock import patch

from coarse_approach.mechanisms import REGISTRY
from coarse_approach.mechanisms.base import End, Reference, Run, Stopped, StopUnverified
from coarse_approach.mechanisms.tdc001 import tdc001_move as motion
from coarse_approach.mechanisms.tdc001.driver import Tdc001
from tests.helpers import cancel_after, free_run
from tests.tdc001.fakes import BenchController


class DriverTests(unittest.TestCase):
    def setUp(self):
        now = 0.0

        def advance(seconds):
            nonlocal now
            now += seconds

        for replacement in (patch.object(motion.time, "monotonic", lambda: now),
                            patch.object(motion.time, "sleep", advance)):
            replacement.start()
            self.addCleanup(replacement.stop)
        self.lines = []

    def log(self, message, visible=True):
        self.lines.append(message)

    def make(self, position=500_000, settings=None, connect=True, kinesis_check=lambda: None, **options):
        self.unit = BenchController(position, **options)
        self.stage = Tdc001(settings or {}, self.log, connect=self.unit.connect, kinesis_check=kinesis_check)
        if connect:
            self.connection = self.stage.connect()
        return self.stage

    def test_registered(self):
        self.assertIs(REGISTRY["tdc001"], Tdc001)

    def test_connect_permits_motion_for_bench_identity(self):
        self.make()
        self.assertTrue(self.connection.motion_permitted)
        self.assertEqual(self.connection.identity, "TDC001 connected · USB 83812081")

    def test_connect_locks_motion_for_other_identity(self):
        stage = self.make(identity=("TDC001", 0x83000002, 0x00010007))
        self.assertFalse(self.connection.motion_permitted)
        self.assertIn("differs from the measured bench setup", self.connection.reason)
        with self.assertRaisesRegex(RuntimeError, "Motion locked"):
            stage.jog(500, free_run())
        self.assertEqual(self.unit.sent(0x0448), [])

    def test_connect_locks_motion_for_bad_limit_modes(self):
        self.make(limits=(0, 0))
        self.assertFalse(self.connection.motion_permitted)
        self.assertIn("hardware limit inputs", self.connection.reason)

    def test_kinesis_running_fails_connect(self):
        def running():
            raise RuntimeError("Close Kinesis before opening the controller from this script.")

        stage = self.make(connect=False, kinesis_check=running)
        with self.assertRaisesRegex(RuntimeError, "Close Kinesis"):
            stage.connect()
        self.assertFalse(hasattr(self.unit, "opened"))

    def test_disconnect_closes_the_port_and_is_safe_twice(self):
        stage = self.make()
        stage.disconnect()
        stage.disconnect()
        self.assertTrue(self.unit.closed)

    def test_unreferenced_reading_uses_counter_zero(self):
        reading = self.make(500_000).poll()
        self.assertIs(reading.reference, Reference.NONE)
        self.assertAlmostEqual(reading.mm, 500_000 * 50 / 1_228_800)
        self.assertEqual(reading.native, 500_000)
        self.assertTrue(reading.enabled)
        self.assertIsNone(reading.fault)

    def test_poll_maps_top_limit_to_low_limit_and_sets_one_end_reference(self):
        reading = self.make(0).poll()
        self.assertTrue(reading.low_limit)
        self.assertFalse(reading.high_limit)
        self.assertIs(reading.reference, Reference.ONE_END)
        self.assertEqual(reading.mm, 0)

    def test_bottom_switch_estimates_origin_from_saved_span(self):
        reading = self.make(1_250_000, settings={"span_counts": 1_250_000}).poll()
        self.assertTrue(reading.high_limit)
        self.assertAlmostEqual(reading.mm, 50)

    def test_jog_moves_and_reports_coordinate_reached(self):
        result = self.make().jog(2500, free_run())
        self.assertEqual(result.reading.native, 502_500)
        self.assertEqual(result.detail, "coordinate reached")

    def test_jog_into_switch_reports_contact(self):
        result = self.make(1_249_500).jog(2500, free_run())
        self.assertEqual(result.detail, "bottom switch contact")
        self.assertTrue(result.reading.high_limit)

    def test_seek_end_finds_the_top(self):
        result = self.make(25_000).seek_end(End.LOW, free_run())
        self.assertEqual(result.detail, "top switch contact")
        self.assertEqual(result.reading.native, 0)

    def test_home_sets_both_ends_and_persists_span(self):
        stage = self.make(25_000)
        result = stage.home(free_run())
        self.assertEqual(result.detail, "both ends referenced")
        self.assertIs(result.reading.reference, Reference.BOTH_ENDS)
        self.assertEqual(stage.settings()["span_counts"], 1_250_000)
        self.assertAlmostEqual(stage.native_to_mm(625_000), 25)

    def test_jog_is_clamped_after_home(self):
        stage = self.make(25_000)
        stage.home(free_run())
        stage.jog(-10_000, free_run())
        result = stage.jog(50_000, free_run())
        self.assertEqual(result.reading.native, 1_250_000)

    def test_move_to_mm_after_home(self):
        stage = self.make(25_000)
        stage.home(free_run())
        result = stage.move_to_mm(25, free_run())
        self.assertEqual(result.reading.native, 625_000)
        self.assertEqual(result.detail, "coordinate reached")

    def test_move_to_mm_before_home_raises_value_error(self):
        with self.assertRaises(ValueError):
            self.make().move_to_mm(10, free_run())
        self.assertEqual(self.unit.sent(0x0453), [])

    def test_reference_is_lost_on_reconnect(self):
        stage = self.make(25_000)
        stage.home(free_run())
        stage.disconnect()
        stage.connect()
        stage.jog(-10_000, free_run())      # home finishes resting on the bottom switch
        self.assertIsNot(stage.poll().reference, Reference.BOTH_ENDS)
        with self.assertRaises(ValueError):
            stage.move_to_mm(10, free_run())

    def test_speed_is_written_before_command(self):
        stage = self.make()
        stage.speed_percent = 50
        stage.jog(2500, free_run())
        self.assertEqual(self.unit.velocities, [82_465])

    def test_cancel_before_movement_raises_stopped_and_sends_no_move(self):
        with self.assertRaises(Stopped):
            self.make().jog(2500, cancel_after(0))
        self.assertEqual(self.unit.sent(0x0448), [])

    def test_cancel_during_move_raises_stopped_with_idle_reading(self):
        with self.assertRaises(Stopped) as caught:
            self.make().jog(50_000, cancel_after(2))
        self.assertFalse(caught.exception.reading.moving)
        self.assertEqual(len(self.unit.sent(0x0465)), 1)

    def test_unconfirmed_stop_raises_stop_unverified_with_cut_power_text(self):
        stage = self.make()
        seen = []

        def cancelled():
            if len(seen) >= 2:
                self.unit.stuck = True
                return True
            return False

        with self.assertRaises(StopUnverified) as caught:
            stage.jog(50_000, Run(cancelled=cancelled, on_reading=seen.append))
        self.assertIn("CUT POWER", str(caught.exception))
        self.assertTrue(str(caught.exception).startswith("STOP could not be verified"))

    def test_usb_loss_during_slow_home_phase_still_reports_cut_power(self):
        stage = self.make(25_000)
        record = self.log

        slow = []

        def unplug_when_slow(message, visible=True):
            # Pull the cable as the first slow move is sent, so a stop is attempted and fails,
            # and the slow-approach restore then fails too and replaces the error.
            record(message, visible)
            if message.startswith("Slow approach active"):
                slow.append(True)
            elif slow and message.startswith(("Relative move", "Absolute move")):
                self.unit.unplugged = True

        stage.log = unplug_when_slow
        with self.assertRaises(StopUnverified) as caught:
            stage.home(free_run())
        self.assertIn("CUT POWER", str(caught.exception))

    def test_usb_loss_during_poll_raises_os_error(self):
        stage = self.make()
        self.unit.unplugged = True
        with self.assertRaises(OSError):
            stage.poll()

    def test_apt_wire_lines_are_hidden_from_the_visible_log(self):
        visible = []
        self.log = lambda message, visible_flag=True: visible.append(message) if visible_flag else None
        self.make().jog(2500, free_run())
        self.assertFalse([line for line in visible if line.startswith("APT ")])
        self.assertTrue([line for line in visible if line.startswith("Move complete")])

    def test_compensation_reads_backlash_and_can_be_zeroed(self):
        stage = self.make()
        self.assertEqual(stage.compensation(), 246)
        with stage.zeroed_compensation(free_run()):
            self.assertEqual(stage.compensation(), 0)
        self.assertEqual(stage.compensation(), 246)

    # Review Focus 4: hand-edited or stale settings.
    def test_clean_settings_rejects_out_of_range_span(self):
        self.assertEqual(Tdc001.clean_settings({"span_counts": 900_000})["span_counts"], 1_228_800)
        self.assertEqual(Tdc001.clean_settings({"span_counts": 1_283_536.0})["span_counts"], 1_228_800)
        self.assertEqual(Tdc001.clean_settings({"span_counts": 1_283_536})["span_counts"], 1_283_536)

    def test_clean_settings_rejects_speed_55_and_unsorted_steps(self):
        cleaned = Tdc001.clean_settings({"travel_speed_percent": 55, "jog_counts": [2500, 500, 10_000, 50_000]})
        self.assertEqual(cleaned["travel_speed_percent"], 100)
        self.assertEqual(cleaned["jog_counts"], [500, 2500, 10_000, 50_000])


if __name__ == "__main__":
    unittest.main()
