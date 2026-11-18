from contextlib import contextmanager
from dataclasses import replace
import csv
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from coarse_approach import trials
from coarse_approach.mechanisms.base import End, Run, Stopped
from coarse_approach.mechanisms.simulated import Simulated
from coarse_approach.trials import REVERSAL, SAME_DIRECTION, TrialPlan
from tests.helpers import FakeClock, free_run, quiet_log


TEMPLATE = ("trial_id,mechanism_id,test_condition,direction,commanded_position_um,measured_position_um,"
            "reference_uncertainty_k2_um,payload_mass_kg,valid,notes")


class Compensated(Simulated):
    """A simulated stage that reports controller-side compensation."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.value = 246
        self.entered = self.exited = 0
        self.fail_polls = False
        self.stops = 0
        self.report_moving = False
        self.trip_limit = False

    def compensation(self):
        return self.value

    @contextmanager
    def zeroed_compensation(self, run):
        self.entered += 1
        original, self.value = self.value, 0
        try:
            yield
        finally:
            self.value = original
            self.exited += 1

    def poll(self):
        if self.fail_polls:
            raise OSError("device gone")
        reading = super().poll()
        if self.report_moving:
            reading = replace(reading, moving=True)
        if self.trip_limit:
            reading = replace(reading, high_limit=True)
        return reading

    def stop(self):
        self.stops += 1
        self.report_moving = False
        return super().stop()


class TrialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.clock = FakeClock()
        self.stage = self.make(Simulated)
        self.rows = []

    def make(self, cls, home=True):
        stage = cls({}, quiet_log, clock=self.clock, sleep=self.clock.sleep, seed=1)
        stage.connect()
        if home:
            stage.home(free_run())
        return stage

    def plan(self, **changes):
        values = dict(kind=SAME_DIRECTION, target_mm=25.0, backoff_mm=1.0, approach_from=End.LOW,
                      repeats=5, dwell_s=0.5, mechanism_id="MTS50", payload_kg=0.3, notes="bench A")
        values.update(changes)
        return TrialPlan(**values)

    def run_plan(self, plan, stage=None, run=None, on_phase=None, name="out.csv"):
        stage = stage or self.stage
        self.path = self.folder / name
        return trials.run_trials(stage, plan, run or free_run(), self.path, self.rows.append,
                                 sleep=self.clock.sleep, on_phase=on_phase)

    def read(self):
        with self.path.open(newline="", encoding="utf-8") as stream:
            return list(csv.DictReader(stream))

    # Input ------------------------------------------------------------------

    def test_parse_number_accepts_decimal_point_rejects_comma_empty_text_nan(self):
        self.assertEqual(trials.parse_number(" 12.5 "), 12.5)
        self.assertEqual(trials.parse_number("3"), 3.0)
        for text in ("12,5", "", "   ", "abc", "nan", "inf", "1e999"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                trials.parse_number(text)

    def test_validate_accepts_a_good_plan(self):
        trials.validate(self.plan(), self.stage, self.stage.poll())

    def test_validate_requires_both_ends(self):
        stage = self.make(Simulated, home=False)
        with self.assertRaisesRegex(ValueError, "Home both ends"):
            trials.validate(self.plan(), stage, stage.poll())

    def test_validate_rejects_backoff_outside_travel(self):
        with self.assertRaisesRegex(ValueError, "back-off"):
            trials.validate(self.plan(target_mm=0.5, backoff_mm=1.0), self.stage, self.stage.poll())
        trials.validate(self.plan(target_mm=0.5, backoff_mm=1.0, approach_from=End.HIGH),
                        self.stage, self.stage.poll())

    def test_validate_reversal_needs_both_sides_in_travel(self):
        with self.assertRaisesRegex(ValueError, "back-off"):
            trials.validate(self.plan(kind=REVERSAL, target_mm=49.5, backoff_mm=1.0, approach_from=End.LOW),
                            self.stage, self.stage.poll())

    def test_validate_rejects_bad_numbers(self):
        for changes in (dict(repeats=0), dict(repeats=501), dict(dwell_s=-1), dict(dwell_s=601),
                        dict(backoff_mm=0), dict(target_mm=50.5), dict(target_mm=float("nan")),
                        dict(payload_kg=-1), dict(kind="other"), dict(repeats=2.5)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                trials.validate(self.plan(**changes), self.stage, self.stage.poll())

    def test_validate_requires_mechanism_id_for_real_hardware_only(self):
        trials.validate(self.plan(mechanism_id=""), self.stage, self.stage.poll())
        real = self.make(Compensated)
        real.description = Compensated.description.__class__(**{**Compensated.description.__dict__,
                                                                "simulated": False})
        with self.assertRaisesRegex(ValueError, "mechanism ID"):
            trials.validate(self.plan(mechanism_id="  "), real, real.poll())

    def test_validate_rejects_zero_compensation_when_unsupported(self):
        with self.assertRaisesRegex(ValueError, "compensation"):
            trials.validate(self.plan(zero_compensation=True), self.stage, self.stage.poll())

    def test_validate_can_be_told_about_compensation_without_asking_the_mechanism(self):
        # The window validates on the GUI thread and must not talk to the controller from there.
        trials.validate(self.plan(zero_compensation=True), self.stage, self.stage.poll(), has_compensation=True)
        stage = self.make(Compensated)
        with self.assertRaisesRegex(ValueError, "compensation"):
            trials.validate(self.plan(zero_compensation=True), stage, stage.poll(), has_compensation=False)

    def test_csv_path_names_mechanism_kind_and_time(self):
        when = datetime(2026, 11, 18, 3, 4, 5, tzinfo=timezone.utc)
        real = self.make(Compensated)
        real.description = Compensated.description.__class__(**{**Compensated.description.__dict__,
                                                                "simulated": False})
        path = trials.csv_path(self.folder, self.plan(mechanism_id="MTS50 #2/a"), real, when)
        self.assertEqual(path, self.folder / "trials_MTS50_2_a_repeat_same_direction_20261118T030405Z.csv")

    # Running ------------------------------------------------------------------

    def test_same_direction_writes_n_rows_all_direction_1(self):
        result = self.run_plan(self.plan())
        rows = self.read()
        self.assertEqual(len(rows), 5)
        self.assertEqual([row["direction"] for row in rows], ["1"] * 5)
        self.assertEqual([row["valid"] for row in rows], ["1"] * 5)
        self.assertEqual([row["trial_id"] for row in rows], ["1", "2", "3", "4", "5"])
        self.assertEqual([row["test_condition"] for row in rows], ["repeat_same_direction"] * 5)
        self.assertEqual(result.detail, "5 trials recorded")
        self.assertEqual(len(self.rows), 5)

    def test_approach_from_high_gives_direction_minus_1(self):
        self.run_plan(self.plan(approach_from=End.HIGH, repeats=2))
        self.assertEqual([row["direction"] for row in self.read()], ["-1", "-1"])

    def test_reversal_alternates_direction(self):
        self.run_plan(self.plan(kind=REVERSAL, repeats=4))
        rows = self.read()
        self.assertEqual([row["direction"] for row in rows], ["1", "-1", "1", "-1"])
        self.assertEqual({row["test_condition"] for row in rows}, {"reversal"})

    def test_header_matches_columns_and_measured_columns_are_blank(self):
        self.run_plan(self.plan(repeats=2))
        header = self.path.read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(header, ",".join(trials.COLUMNS))
        for row in self.read():
            self.assertEqual(row["measured_position_um"], "")
            self.assertEqual(row["reference_uncertainty_k2_um"], "")

    def test_first_ten_columns_equal_positioning_template(self):
        self.assertEqual(",".join(trials.COLUMNS[:10]), TEMPLATE)

    def test_row_values(self):
        self.run_plan(self.plan(repeats=1))
        row = self.read()[0]
        self.assertEqual(row["mechanism_id"], "SIMULATED")
        self.assertEqual(float(row["commanded_position_um"]), 25_000)
        self.assertEqual(float(row["payload_mass_kg"]), 0.3)
        self.assertTrue(row["notes"].startswith("nominal scale; encoder only; bench A"))
        self.assertEqual(row["native_unit"], "counts")
        self.assertEqual(int(row["commanded_native"]), self.stage.mm_to_native(25))
        self.assertEqual(row["speed_percent"], "100")
        self.assertEqual(row["compensation_native"], "")
        self.assertEqual(row["reference"], "Referenced to both switches")
        for column in ("command_utc", "settled_utc", "dwell_end_utc"):
            datetime.fromisoformat(row[column])

    def test_simulated_run_is_labelled_simulated_in_file_and_filename(self):
        path = trials.csv_path(self.folder, self.plan(mechanism_id="MTS50"), self.stage,
                               datetime(2026, 11, 18, tzinfo=timezone.utc))
        self.assertIn("trials_SIMULATED_", path.name)
        self.run_plan(self.plan(mechanism_id="MTS50", repeats=1))
        self.assertEqual(self.read()[0]["mechanism_id"], "SIMULATED")

    def test_settle_error_is_settled_minus_commanded(self):
        self.run_plan(self.plan(repeats=3))
        for row in self.read():
            self.assertEqual(int(row["settle_error_native"]),
                             int(row["settled_native"]) - int(row["commanded_native"]))
            self.assertLessEqual(abs(int(row["settle_error_native"])), 3)

    def test_dwell_takes_the_requested_time(self):
        before = self.clock.now
        self.run_plan(self.plan(repeats=1, dwell_s=30))
        self.assertGreater(self.clock.now - before, 30)

    def test_summarize_ignores_invalid_rows(self):
        rows = [{"valid": "1", "settle_error_native": "2"}, {"valid": "1", "settle_error_native": "-2"},
                {"valid": "0", "settle_error_native": ""}, {"valid": "0", "settle_error_native": "900"}]
        summary = trials.summarize(rows)
        self.assertEqual((summary.n, summary.mean, summary.span), (2, 0, 4))
        self.assertAlmostEqual(summary.sd, 8 ** 0.5)
        self.assertEqual(trials.summarize([]), trials.Summary(0, None, None, None))
        self.assertIsNone(trials.summarize(rows[:1]).sd)

    def test_compensation_recorded_as_found(self):
        stage = self.make(Compensated)
        self.run_plan(self.plan(repeats=2), stage=stage)
        self.assertEqual([row["compensation_native"] for row in self.read()], ["246", "246"])
        self.assertEqual(stage.entered, 0)

    def test_zero_compensation_runs_inside_the_zeroed_context(self):
        stage = self.make(Compensated)
        self.run_plan(self.plan(repeats=2, zero_compensation=True), stage=stage)
        self.assertEqual([row["compensation_native"] for row in self.read()], ["0", "0"])
        self.assertEqual((stage.entered, stage.exited, stage.value), (1, 1, 246))

    def test_run_ends_at_a_limit_contact(self):
        result = self.run_plan(self.plan(target_mm=0.0, approach_from=End.HIGH, repeats=3))
        rows = self.read()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["valid"], "0")
        self.assertIn("switch contact", rows[0]["notes"])
        self.assertIn("ended at limit", result.detail)

    # Review Focus 2: Stop while nothing is moving.
    def stop_in_phase(self, wanted_phase, wanted_trial, stage=None, **changes):
        flag = []
        marks = []

        def on_phase(trial, phase):
            if (trial, phase) == (wanted_trial, wanted_phase):
                flag.append(True)
                marks.append(self.clock.now)

        run = Run(cancelled=lambda: bool(flag), on_reading=lambda reading: None)
        with self.assertRaises(Stopped):
            self.run_plan(self.plan(**changes), stage=stage, run=run, on_phase=on_phase)
        return marks[0]

    def test_stop_during_dwell_ends_within_one_slice_and_writes_invalid_row(self):
        marked = self.stop_in_phase("dwell", 2, dwell_s=60)
        self.assertLess(self.clock.now - marked, 0.2)
        rows = self.read()
        self.assertEqual([row["valid"] for row in rows], ["1", "0"])
        self.assertIn("stopped by operator", rows[1]["notes"])

    def test_stop_during_settle_wait_writes_invalid_row_and_keeps_earlier_rows(self):
        marked = self.stop_in_phase("settle", 3)
        self.assertLess(self.clock.now - marked, 0.2)
        self.assertEqual([row["valid"] for row in self.read()], ["1", "1", "0"])

    def test_zeroed_compensation_is_exited_when_stopped(self):
        stage = self.make(Compensated)
        self.stop_in_phase("dwell", 1, stage=stage, zero_compensation=True, dwell_s=60)
        self.assertEqual((stage.entered, stage.exited, stage.value), (1, 1, 246))

    # Review Focus 1: the cable is pulled mid-run.
    def test_os_error_mid_run_keeps_written_rows_on_disk(self):
        stage = self.make(Compensated)

        def on_phase(trial, phase):
            if (trial, phase) == (4, "settle"):
                stage.fail_polls = True

        with self.assertRaises(OSError):
            self.run_plan(self.plan(repeats=10), stage=stage, on_phase=on_phase)
        rows = self.read()
        self.assertEqual([row["valid"] for row in rows], ["1", "1", "1", "0"])
        self.assertIn("device gone", rows[3]["notes"])

    def test_stop_while_still_moving_sends_a_stop_to_the_mechanism(self):
        stage = self.make(Compensated)
        flag = []

        def on_phase(trial, phase):
            if (trial, phase) == (1, "settle"):
                stage.report_moving = True
                flag.append(True)

        run = Run(cancelled=lambda: bool(flag), on_reading=lambda reading: None)
        with self.assertRaises(Stopped) as caught:
            self.run_plan(self.plan(), stage=stage, run=run, on_phase=on_phase)
        self.assertEqual(stage.stops, 1)
        self.assertFalse(caught.exception.reading.moving)

    def test_stop_while_idle_does_not_send_a_stop(self):
        stage = self.make(Compensated)
        self.stop_in_phase("dwell", 1, stage=stage, dwell_s=60)
        self.assertEqual(stage.stops, 0)

    def test_reading_that_changes_state_during_dwell_is_not_a_valid_row(self):
        stage = self.make(Compensated)

        def on_phase(trial, phase):
            stage.trip_limit = (trial, phase) == (2, "dwell")

        self.run_plan(self.plan(repeats=3), stage=stage, on_phase=on_phase)
        rows = self.read()
        self.assertEqual([row["valid"] for row in rows], ["1", "0", "1"])
        self.assertIn("during dwell", rows[1]["notes"])

    def test_validate_needs_points_strictly_inside_travel_and_a_real_backoff(self):
        for changes in (dict(target_mm=0.0, approach_from=End.HIGH), dict(target_mm=50.0),
                        dict(target_mm=1.0, backoff_mm=1.0),
                        dict(target_mm=49.0, backoff_mm=1.0, approach_from=End.HIGH),
                        dict(backoff_mm=0.0005)):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                trials.validate(self.plan(**changes), self.stage, self.stage.poll())

    def test_file_that_cannot_be_created_is_a_rejection_not_a_lost_connection(self):
        with self.assertRaisesRegex(ValueError, "Could not create the trial file"):
            trials.run_trials(self.stage, self.plan(), free_run(), self.folder / "missing" / "out.csv",
                              self.rows.append, sleep=self.clock.sleep)

    def test_existing_file_is_not_overwritten_and_nothing_moves(self):
        (self.folder / "out.csv").write_text("keep me", encoding="utf-8")
        before = self.stage.poll().native
        with self.assertRaises(ValueError):
            self.run_plan(self.plan())
        self.assertEqual((self.folder / "out.csv").read_text(encoding="utf-8"), "keep me")
        self.assertEqual(self.stage.poll().native, before)


if __name__ == "__main__":
    unittest.main()
