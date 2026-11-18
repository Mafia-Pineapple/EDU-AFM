import unittest
from unittest.mock import patch

from coarse_approach.mechanisms.tdc001 import tdc001_move as motion
from coarse_approach.mechanisms.tdc001.backlash import read_backlash, zero_backlash
from tests.tdc001.fakes import BenchController


class BacklashTests(unittest.TestCase):
    def setUp(self):
        now = 0.0

        def advance(seconds):
            nonlocal now
            now += seconds

        for replacement in (patch.object(motion.time, "monotonic", lambda: now),
                            patch.object(motion.time, "sleep", advance)):
            replacement.start()
            self.addCleanup(replacement.stop)
        self.unit = BenchController(500_000)
        self.lines = []
        self.io = self.unit.read, self.unit.write, self.lines.append

    def test_reads_246(self):
        self.assertEqual(read_backlash(*self.io), 246)

    def test_zero_then_restore_writes_0_then_246(self):
        with zero_backlash(*self.io):
            self.assertEqual(self.unit.backlash, 0)
        self.assertEqual(self.unit.backlash, 246)
        self.assertEqual(len(self.unit.sent(0x043A)), 2)
        self.assertIn("Backlash compensation 246 counts set to 0 for this run.", self.lines)
        self.assertIn("Backlash compensation restored to 246 counts.", self.lines)

    def test_already_zero_writes_nothing(self):
        self.unit.backlash = 0
        with zero_backlash(*self.io):
            pass
        self.assertEqual(self.unit.sent(0x043A), [])

    def test_restores_after_exception_in_body(self):
        with self.assertRaises(KeyError):
            with zero_backlash(*self.io):
                raise KeyError("trial failed")
        self.assertEqual(self.unit.backlash, 246)

    def test_restores_after_keyboard_interrupt_in_body(self):
        with self.assertRaises(KeyboardInterrupt):
            with zero_backlash(*self.io):
                raise KeyboardInterrupt
        self.assertEqual(self.unit.backlash, 246)

    def test_refuses_while_moving(self):
        self.unit.state, self.unit.target, self.unit.departing = "moving", 505_000, True
        with self.assertRaisesRegex(RuntimeError, "stationary"):
            with zero_backlash(*self.io):
                self.fail("the body must not run")
        self.assertEqual(self.unit.sent(0x043A), [])

    def test_readback_mismatch_raises(self):
        self.unit.ignore_backlash_write = True
        with self.assertRaisesRegex(RuntimeError, "did not match the controller readback"):
            with zero_backlash(*self.io):
                self.fail("the body must not run")

    def test_restore_mismatch_raises_original_could_not_be_restored(self):
        with self.assertRaisesRegex(RuntimeError, "Original backlash compensation could not be restored"):
            with zero_backlash(*self.io):
                self.unit.ignore_backlash_write = True

    def test_original_value_is_logged_before_anything_is_written(self):
        with zero_backlash(*self.io):
            pass
        found = self.lines.index("Backlash compensation as found: 246 counts.")
        first_write = next(i for i, line in enumerate(self.lines) if line.startswith("APT TX 3a 04"))
        self.assertLess(found, first_write)

    def test_failed_readback_after_writing_zero_attempts_a_restore(self):
        original_write = self.unit.write

        def drop_after_zero(packet):
            original_write(packet)
            if packet[0] == 0x3A and packet[1] == 0x04:
                self.unit.unplugged = True

        with self.assertRaises((OSError, RuntimeError)) as caught:
            with zero_backlash(self.unit.read, drop_after_zero, self.lines.append):
                self.fail("the body must not run")
        self.assertIn("may be left at 0", str(caught.exception))
        self.assertTrue([line for line in self.lines if "NOT restored" in line])

    def test_restore_failure_on_normal_exit_is_logged_and_names_the_risk(self):
        with self.assertRaisesRegex(RuntimeError, "may be left at 0"):
            with zero_backlash(*self.io):
                self.unit.unplugged = True
        self.assertTrue([line for line in self.lines if "NOT restored" in line])

    def test_unverified_stop_keeps_its_fault_and_adds_the_compensation_warning(self):
        from coarse_approach.mechanisms.base import StopUnverified
        with self.assertRaises(StopUnverified) as caught:
            with zero_backlash(*self.io):
                self.unit.unplugged = True
                raise StopUnverified("STOP could not be verified: x. CUT POWER if the stage is moving.")
        self.assertIn("CUT POWER", str(caught.exception))
        self.assertIn("may be left at 0", str(caught.exception))

    def test_rejects_original_above_246(self):
        self.unit.backlash = 300
        with self.assertRaisesRegex(RuntimeError, "exceeds the bench allowance"):
            with zero_backlash(*self.io):
                self.fail("the body must not run")
        self.assertEqual(self.unit.sent(0x043A), [])


if __name__ == "__main__":
    unittest.main()
