"""Behaviour every mechanism driver must share."""

import json
import unittest

from coarse_approach.mechanisms.base import Reading, Stopped, StopUnverified
from coarse_approach.mechanisms.simulated import Simulated
from coarse_approach.mechanisms.tdc001.driver import Tdc001
from tests.helpers import FakeClock, cancel_after, quiet_log
from tests.tdc001.fakes import BenchController


class ContractMixin:
    cls = None

    def make(self):
        raise NotImplementedError

    def test_poll_returns_reading(self):
        self.assertIsInstance(self.make().poll(), Reading)

    def test_four_increasing_jog_steps(self):
        steps = self.make().jog_steps()
        self.assertEqual(len(steps), 4)
        self.assertEqual(list(steps), sorted(set(steps)))

    def test_mm_native_round_trip(self):
        stage = self.make()
        for native in (0, 12_345, 400_000):
            self.assertLessEqual(abs(stage.mm_to_native(stage.native_to_mm(native)) - native), 1)

    def test_cancelled_jog_never_returns_a_result(self):
        stage = self.make()
        with self.assertRaises((Stopped, StopUnverified)):
            stage.jog(stage.jog_steps()[-1], cancel_after(0))

    def test_clean_settings_of_nothing_is_defaults(self):
        self.assertEqual(self.cls.clean_settings({}), self.cls.DEFAULT_SETTINGS)
        self.assertEqual(self.cls.clean_settings("nonsense"), self.cls.DEFAULT_SETTINGS)

    def test_settings_are_json_serialisable(self):
        json.dumps(self.make().settings())

    def test_description_names_both_ends(self):
        description = self.cls.description
        self.assertTrue(description.low_name and description.high_name and description.native_unit)


class SimulatedContract(ContractMixin, unittest.TestCase):
    cls = Simulated

    def make(self):
        clock = FakeClock()
        stage = Simulated({}, quiet_log, clock=clock, sleep=clock.sleep, seed=1)
        stage.connect()
        return stage


class Tdc001Contract(ContractMixin, unittest.TestCase):
    cls = Tdc001

    def make(self):
        unit = BenchController(500_000)
        stage = Tdc001({}, quiet_log, connect=unit.connect, kinesis_check=lambda: None)
        stage.connect()
        return stage


if __name__ == "__main__":
    unittest.main()
