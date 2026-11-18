"""Offline checks for native homing packets and motion guards."""

import struct
import unittest
from unittest.mock import Mock, patch

from coarse_approach.mechanisms.tdc001 import tdc001_apt as apt
from coarse_approach.mechanisms.tdc001 import tdc001_home as homing


class Controller:
    def __init__(self, *, limits=(2, 3), initial_status=homing.ENABLED, outcome="home", samples=()):
        self.settings = (1, 2, 1, 137439, 24576)
        self.limits = limits
        self.initial_status = initial_status
        self.outcome = outcome
        self.samples = iter(samples)
        self.buffer = bytearray()
        self.packets = []
        self.state = "idle"

    def reply(self, message, payload):
        self.buffer.extend(apt.HEADER.pack(message, len(payload), 0x80, 0) + payload)

    def read(self, size):
        data = self.buffer[:size]
        del self.buffer[:size]
        return data

    def write(self, packet):
        message, parameter, _, _ = apt.HEADER.unpack_from(packet)
        self.packets.append((message, parameter))
        if message == 0x0441:
            self.reply(0x0442, homing.HOME_FIELDS.pack(*self.settings))
        elif message == 0x0424:
            self.reply(0x0425, homing.LIMIT_FIELDS.pack(1, *self.limits, 73728, 24576, 1))
        elif message == 0x0429:
            self.reply(0x042A, struct.pack("<HI", 1, self.initial_status))
        elif message == 0x0440:
            self.settings = homing.HOME_FIELDS.unpack_from(packet, 6)
        elif message == 0x0443:
            self.state = "homing"
            self.last_home_sample = (15000, self.initial_status)
        elif message == 0x0465:
            self.state = "stopped"
            self.reply(0x0466, struct.pack("<HiHhI", 1, 15000, 0, 0, homing.ENABLED))
        elif message == 0x0490:
            position, status = 15000, self.initial_status
            if self.state in {"homing", "homed"}:
                position, status = next(self.samples, self.last_home_sample)
                if self.outcome == "opposite":
                    selected = 1 if self.settings[2] == 4 else 2
                    status |= 3 ^ selected
                elif self.outcome == "overtravel":
                    position = 120001
                    status |= 0x0200
                elif self.outcome == "home":
                    position, status = 0, homing.ENABLED | homing.HOMED
                if self.state == "homing" and status & homing.HOMED:
                    self.buffer.extend(apt.HEADER.pack(0x0444, 1, 0, 0))
                    self.state = "homed"
                self.last_home_sample = position, status
            self.reply(0x0491, struct.pack("<HiHhI", 1, position, 0, 0, status))
        elif message != 0x0492:
            raise AssertionError(f"Unexpected command {message:#06x}.")


class HomingTests(unittest.TestCase):
    def test_inspect_logs_limit_transitions_using_only_read_requests(self):
        controller = Controller(limits=(2, 0))
        status_samples = iter([0, 1, 0, 2])
        write = controller.write

        def next_sample(packet):
            if apt.HEADER.unpack_from(packet)[0] == 0x0490:
                controller.initial_status = homing.ENABLED | next(status_samples)
            write(packet)

        log = Mock()
        with patch.object(homing.time, "sleep"):
            homing.inspect_stage(controller.read, next_sample, 4, log)
        output = [call.args[0] for call in log.call_args_list]
        self.assertIn("Observed limit flags: 0x00, 0x01, 0x02.", output)
        self.assertIn("Limit flags changed 0x00 -> 0x02 at 15000 counts.", output)
        self.assertTrue(all(message in {0x0441, 0x0424, 0x0429, 0x0490}
                            for message, _ in controller.packets))

    def run_home(self, controller, end="reverse", **options):
        now = 0.0

        def advance(seconds):
            nonlocal now
            now += seconds

        with patch.object(homing.time, "sleep", advance), patch.object(homing.time, "monotonic", lambda: now):
            return homing.home_stage(controller.read, controller.write, end, 10, 100000,
                                     Mock(), Mock(), **options)

    def test_native_home_selects_each_switch_and_restores_settings(self):
        for end, expected in (("forward", (1, 1, 4, 137439, 24576)),
                              ("reverse", (1, 2, 1, 137439, 24576))):
            with self.subTest(end=end):
                controller = Controller()
                write = controller.write

                def check_home(packet):
                    if apt.HEADER.unpack_from(packet)[0] == 0x0443:
                        self.assertEqual(controller.settings, expected)
                    write(packet)

                controller.write = check_home
                self.assertEqual(self.run_home(controller, end), 0)
                self.assertIn((0x0443, 1), controller.packets)
                self.assertEqual(controller.settings, (1, 2, 1, 137439, 24576))
                self.assertEqual(controller.packets.count((0x0440, 14)), 2 if end == "forward" else 0)

    def test_rejects_unconfigured_limits_and_inhibited_status_before_motion(self):
        for controller in (Controller(limits=(2, 0)), Controller(initial_status=0xB03C4100)):
            with self.subTest(controller=controller):
                with self.assertRaisesRegex(RuntimeError, "hardware limit|motion inhibit"):
                    self.run_home(controller, "forward")
                self.assertTrue(all(message in {0x0441, 0x0424, 0x0490}
                                    for message, _ in controller.packets))

    def test_opposite_switch_and_overtravel_send_immediate_stop(self):
        for outcome, error in (("opposite", "Opposite"), ("overtravel", "travel allowance")):
            with self.subTest(outcome=outcome):
                controller = Controller(outcome=outcome)
                with self.assertRaisesRegex(RuntimeError, error):
                    self.run_home(controller, "forward")
                self.assertIn((0x0465, 0x0101), controller.packets)
                self.assertEqual(controller.settings, (1, 2, 1, 137439, 24576))

    def test_home_waits_for_opposite_switch_to_clear(self):
        enabled = homing.ENABLED
        for end, opposite in (("forward", 2), ("reverse", 1)):
            with self.subTest(end=end):
                controller = Controller(
                    initial_status=enabled | opposite, outcome="scripted",
                    samples=[(15000, enabled | opposite), (15001, enabled | opposite),
                             (15002, enabled), (0, enabled | homing.HOMED)],
                )
                self.assertEqual(self.run_home(controller, end, release_timeout_s=1,
                                               release_travel_counts=20), 0)
                self.assertNotIn((0x0465, 0x0101), controller.packets)

    def test_home_completion_waits_for_switch_clear_and_stable_position(self):
        enabled = homing.ENABLED
        homed = enabled | homing.HOMED
        controller = Controller(
            outcome="scripted",
            samples=[(14000, enabled | 0x0200 | 2), (0, homed), (1, homed), (1, homed)],
        )
        self.assertEqual(self.run_home(controller), 1)
        self.assertEqual(controller.packets.count((0x0490, 1)), 6)

        controller = Controller(outcome="scripted", samples=[(0, homed | 2)])
        with self.assertRaisesRegex(RuntimeError, "home limit is still active"):
            self.run_home(controller)
        self.assertIn((0x0465, 0x0101), controller.packets)

    def test_bench_top_home_can_release_bottom_and_follow_native_rebase(self):
        enabled = homing.ENABLED | 0x4000
        homing_status = enabled | 0x0200
        samples = [(14950, homing_status | 2), (14700, homing_status)]
        samples.extend((position, homing_status) for position in range(14000, 11999, -1000))
        samples += [(11900, homing_status | 1), (150, homing_status | 1)]
        samples.extend((position, homing_status) for position in range(1000, 24001, 1000))
        samples += [(24576, homing_status), (0, enabled | homing.HOMED)]
        controller = Controller(limits=(2, 0), initial_status=enabled | 2,
                                outcome="scripted", samples=samples)
        self.assertEqual(self.run_home(controller, "top", bench=True, release_timeout_s=6,
                                       release_travel_counts=4000), 0)
        self.assertIn((0x0443, 1), controller.packets)
        self.assertNotIn((0x0440, 14), controller.packets)
        self.assertNotIn((0x0465, 0x0101), controller.packets)

    def test_bench_home_stops_for_an_encoder_jump_before_the_top_switch(self):
        controller = Controller(limits=(2, 0), outcome="scripted",
                                samples=[(0, homing.ENABLED | 0x0200)])
        with self.assertRaisesRegex(RuntimeError, "Unexpected encoder jump"):
            self.run_home(controller, "top", bench=True)
        self.assertIn((0x0465, 0x0101), controller.packets)

    def test_app_cancellation_stops_an_active_home_and_skips_an_unstarted_home(self):
        controller = Controller()
        with self.assertRaises(KeyboardInterrupt):
            self.run_home(controller, cancel_requested=lambda: (0x0443, 1) in controller.packets)
        self.assertIn((0x0465, 0x0101), controller.packets)

        controller = Controller()
        with self.assertRaises(KeyboardInterrupt):
            self.run_home(controller, cancel_requested=lambda: True)
        self.assertNotIn((0x0443, 1), controller.packets)

    def test_separate_move_completion_during_home_requests_stop(self):
        controller = Controller()
        write = controller.write

        def interleave_completion(packet):
            if apt.HEADER.unpack_from(packet)[0] == 0x0490 and controller.state == "homing":
                controller.reply(0x0464, struct.pack("<HiHhI", 1, 15000, 0, 0, homing.ENABLED))
            write(packet)

        controller.write = interleave_completion
        with self.assertRaisesRegex(RuntimeError, "separate move completion"):
            self.run_home(controller)
        self.assertIn((0x0465, 0x0101), controller.packets)
        self.assertEqual(controller.buffer, b"")

    def test_release_aborts_on_reassertion_overtravel_timeout_or_early_completion(self):
        enabled = homing.ENABLED
        held = enabled | 1
        for samples, timeout, error, exception in (
            ([(15001, enabled), (15002, held)], 1, "became active", RuntimeError),
            ([(15021, enabled)], 1, "release exceeded its encoder", RuntimeError),
            ([(15000, held), (15001, held)], 0.15, "release exceeded its time", TimeoutError),
            ([(0, enabled | homing.HOMED)], 1, "before switch release", RuntimeError),
            ([(15001, enabled | 2)], 1, "before switch release", RuntimeError),
        ):
            with self.subTest(error=error, samples=samples):
                controller = Controller(initial_status=held, outcome="scripted", samples=samples)
                with self.assertRaisesRegex(exception, error):
                    self.run_home(controller, release_timeout_s=timeout, release_travel_counts=20)
                self.assertIn((0x0465, 0x0101), controller.packets)

    def test_release_requires_both_bounds_and_an_initially_clear_home_switch(self):
        for status, bounds, exception in (
            (1, {}, RuntimeError),
            (1, {"release_timeout_s": 1}, ValueError),
            (2, {"release_timeout_s": 1, "release_travel_counts": 20}, RuntimeError),
            (3, {"release_timeout_s": 1, "release_travel_counts": 20}, RuntimeError),
        ):
            with self.subTest(status=status, bounds=bounds):
                controller = Controller(initial_status=homing.ENABLED | status)
                with self.assertRaises(exception):
                    self.run_home(controller, **bounds)
                self.assertNotIn((0x0443, 1), controller.packets)


if __name__ == "__main__":
    unittest.main()
