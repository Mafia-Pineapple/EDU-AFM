import unittest

from coarse_approach.mechanisms.base import End, Reference, Stopped
from coarse_approach.mechanisms.simulated import Simulated
from tests.helpers import FakeClock, cancel_after, free_run, quiet_log


def make(settings=None, connect=True):
    clock = FakeClock()
    stage = Simulated(settings or {}, quiet_log, clock=clock, sleep=clock.sleep, seed=1)
    if connect:
        stage.connect()
    return stage


class SimulatedTests(unittest.TestCase):
    def test_poll_before_connect_fails(self):
        with self.assertRaises(RuntimeError):
            make(connect=False).poll()

    def test_starts_unreferenced_at_400000(self):
        reading = make().poll()
        self.assertEqual(reading.native, 400_000)
        self.assertIs(reading.reference, Reference.NONE)
        self.assertFalse(reading.moving)

    def test_connect_permits_motion(self):
        connection = make(connect=False).connect()
        self.assertTrue(connection.motion_permitted)
        self.assertEqual(connection.reason, "")

    def test_jog_moves_by_requested_distance_within_3_counts(self):
        result = make().jog(10_000, free_run())
        self.assertLessEqual(abs(result.reading.native - 410_000), 3)
        self.assertEqual(result.detail, "coordinate reached")

    def test_jog_reports_readings_while_moving(self):
        readings = []
        make().jog(50_000, free_run(readings))
        self.assertTrue(any(reading.moving for reading in readings))

    def test_home_references_both_ends(self):
        stage = make()
        result = stage.home(free_run())
        self.assertEqual(result.detail, "both ends referenced")
        self.assertIs(result.reading.reference, Reference.BOTH_ENDS)
        self.assertTrue(0 <= result.reading.mm <= 50)

    def test_home_again_while_resting_on_a_switch(self):
        stage = make()
        stage.home(free_run())
        self.assertTrue(stage.poll().high_limit)
        self.assertEqual(stage.home(free_run()).detail, "both ends referenced")
        self.assertEqual(stage.seek_end(End.HIGH, free_run()).detail, "bottom switch contact")

    def test_move_to_mm_requires_both_ends(self):
        with self.assertRaises(ValueError):
            make().move_to_mm(10, free_run())

    def test_move_to_mm_rejects_out_of_range(self):
        stage = make()
        stage.home(free_run())
        for goal in (-0.1, 50.1, float("nan")):
            with self.assertRaises(ValueError):
                stage.move_to_mm(goal, free_run())

    def test_move_to_mm_arrives_within_3_counts(self):
        stage = make()
        stage.home(free_run())
        result = stage.move_to_mm(25, free_run())
        self.assertLessEqual(abs(result.reading.native - stage.mm_to_native(25)), 3)
        self.assertAlmostEqual(result.reading.mm, 25, delta=0.001)

    def test_seek_end_reports_switch_contact(self):
        result = make().seek_end(End.LOW, free_run())
        self.assertTrue(result.reading.low_limit)
        self.assertEqual(result.detail, "top switch contact")
        self.assertIs(result.reading.reference, Reference.ONE_END)

    def test_jog_toward_active_limit_is_refused(self):
        stage = make()
        stage.seek_end(End.LOW, free_run())
        with self.assertRaises(RuntimeError):
            stage.jog(-500, free_run())

    def test_cancel_during_move_raises_stopped(self):
        with self.assertRaises(Stopped) as caught:
            make().jog(50_000, cancel_after(2))
        self.assertFalse(caught.exception.reading.moving)
        self.assertLess(caught.exception.reading.native, 450_000)

    def test_half_speed_takes_twice_as_long(self):
        durations = []
        for percent in (100, 50):
            clock = FakeClock()
            stage = Simulated({}, quiet_log, clock=clock, sleep=clock.sleep, seed=1)
            stage.connect()
            stage.speed_percent = percent
            stage.jog(50_000, free_run())
            durations.append(clock.now)
        self.assertAlmostEqual(durations[1] / durations[0], 2, delta=0.3)

    def test_set_jog_steps_rejects_unsorted_or_out_of_range(self):
        stage = make()
        for steps in ((500, 400, 1000, 2000), (1, 2, 3, 4), (500, 2500, 10_000), (500, 2500, 10_000, 60_000)):
            with self.assertRaises(ValueError):
                stage.set_jog_steps(steps)
        stage.set_jog_steps((200, 400, 800, 1600))
        self.assertEqual(stage.jog_steps(), (200, 400, 800, 1600))
        self.assertEqual(stage.settings()["jog_counts"], [200, 400, 800, 1600])

    def test_clean_settings_falls_back_per_key(self):
        cleaned = Simulated.clean_settings({"travel_speed_percent": 55, "jog_counts": [200, 400, 800, 1600]})
        self.assertEqual(cleaned["travel_speed_percent"], 100)
        self.assertEqual(cleaned["jog_counts"], [200, 400, 800, 1600])
        self.assertEqual(Simulated.clean_settings({"jog_counts": "x"})["jog_counts"], [500, 2500, 10_000, 50_000])

    def test_no_compensation(self):
        self.assertIsNone(make().compensation())


if __name__ == "__main__":
    unittest.main()
