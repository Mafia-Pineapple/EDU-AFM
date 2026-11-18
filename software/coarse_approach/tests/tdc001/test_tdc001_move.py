"""Simulated checks for short signed move requests."""

import struct
import unittest
from unittest.mock import Mock, patch

from coarse_approach.mechanisms.tdc001 import tdc001_apt as apt
from coarse_approach.mechanisms.tdc001 import tdc001_home as homing
from coarse_approach.mechanisms.tdc001 import tdc001_move as motion
from tests.tdc001.test_tdc001_home import Controller


class MoveController(Controller):
    def __init__(self, *, limits=(2, 2), initial_status=homing.ENABLED, fault=None, acceleration=75):
        super().__init__(limits=limits, initial_status=initial_status)
        self.fault = fault
        self.acceleration = acceleration
        self.move_packet = None

    def write(self, packet):
        message, parameter, _, _ = apt.HEADER.unpack_from(packet)
        if message == 0x0414:
            self.reply(0x0415, struct.pack("<Hiii", 1, 0, self.acceleration, 164931))
        elif message == 0x043B:
            self.reply(0x043C, struct.pack("<Hi", 1, 246))
        elif message == 0x0448:
            self.move_packet = packet
            self.state = "moving"
            self.target = 15000 + struct.unpack_from("<Hi", packet, apt.HEADER.size)[1]
            self.started_at = motion.time.monotonic()
        elif message == 0x0490 and self.state == "moving":
            position, status = self.target, homing.ENABLED
            elapsed = motion.time.monotonic() - self.started_at
            if self.fault == "wrong direction":
                position = 15000 - (position - 15000)
            elif self.fault == "limit":
                status |= 1
            elif self.fault == "timeout":
                position = 15000
                status |= 0x10
            elif self.fault == "long move" and elapsed < 8:
                position = 15000 + int((self.target - 15000) * elapsed / 8)
                status |= 0x10
            elif self.fault == "held bottom":
                position = 15000 - 4100
                status |= 0x10 | homing.BOTTOM_LIMIT
            payload = struct.pack("<HiHhI", 1, position, 0, 0, status)
            if not status & homing.MOVING:
                self.reply(0x0464, payload)
            self.reply(0x0491, payload)
        else:
            super().write(packet)
            return
        self.packets.append((message, parameter))


class RelativeMoveTests(unittest.TestCase):
    def run_move(self, controller, displacement, cancel_requested=lambda: False, *, bench=False):
        now = 0.0

        def advance(seconds):
            nonlocal now
            now += seconds

        with patch.object(motion.time, "sleep", advance), patch.object(motion.time, "monotonic", lambda: now):
            return motion.move_stage(controller.read, controller.write, displacement, Mock(),
                                     cancel_requested=cancel_requested, on_status=Mock(), bench=bench)

    def test_signed_request_and_fresh_completion(self):
        for displacement in (-500, 500):
            with self.subTest(displacement=displacement):
                controller = MoveController()
                self.assertEqual(self.run_move(controller, displacement), 15000 + displacement)
                self.assertEqual(controller.move_packet, bytes.fromhex("48 04 06 00 d0 01 01 00")
                                 + struct.pack("<i", displacement))
                self.assertNotIn((0x0465, 0x0101), controller.packets)

    def test_50000_count_move_can_finish_after_the_old_timeout(self):
        for displacement in (-50_000, 50_000):
            with self.subTest(displacement=displacement):
                controller = MoveController(fault="long move")
                self.assertEqual(self.run_move(controller, displacement), 15000 + displacement)
                self.assertEqual(struct.unpack_from("<i", controller.move_packet, 8)[0], displacement)
                self.assertNotIn((0x0465, 0x0101), controller.packets)
        with self.assertRaisesRegex(ValueError, "50000"):
            self.run_move(MoveController(), 50_001)

    def test_long_step_aborts_if_the_starting_limit_does_not_release(self):
        controller = MoveController(limits=(2, 0), initial_status=homing.ENABLED | homing.BOTTOM_LIMIT,
                                    fault="held bottom")
        with self.assertRaisesRegex(RuntimeError, "starting limit did not clear"):
            self.run_move(controller, -50_000, bench=True)
        self.assertIn((0x0465, 0x0101), controller.packets)

    def test_preflight_rejects_without_a_move(self):
        for controller, error in (
            (MoveController(limits=(2, 0)), "hardware limit"),
            (MoveController(initial_status=homing.ENABLED | 1), "limits clear"),
            (MoveController(initial_status=homing.ENABLED | homing.INHIBIT), "motion inhibit"),
            (MoveController(acceleration=76), "Velocity settings"),
        ):
            with self.subTest(error=error):
                with self.assertRaisesRegex(RuntimeError, error):
                    self.run_move(controller, 500)
                self.assertIsNone(controller.move_packet)

    def test_bench_moves_only_away_from_an_active_limit(self):
        for flag, away in ((1, 500), (2, -500)):
            with self.subTest(flag=flag):
                status = homing.ENABLED | 0x4000 | flag
                controller = MoveController(limits=(2, 0), initial_status=status)
                self.assertEqual(self.run_move(controller, away, bench=True), 15000 + away)
                controller = MoveController(limits=(2, 0), initial_status=status)
                with self.assertRaisesRegex(RuntimeError, "points toward the active limit"):
                    self.run_move(controller, -away, bench=True)
                self.assertIsNone(controller.move_packet)

        controller = MoveController(limits=(2, 0), initial_status=homing.ENABLED | 0x40000000)
        with self.assertRaisesRegex(RuntimeError, "motion inhibit"):
            self.run_move(controller, -500, bench=True)
        self.assertIsNone(controller.move_packet)

    def test_motion_faults_and_cancel_request_stop(self):
        for fault, exception in (("wrong direction", RuntimeError), ("limit", RuntimeError),
                                 ("timeout", TimeoutError), ("cancel", KeyboardInterrupt)):
            with self.subTest(fault=fault):
                controller = MoveController(fault=fault)
                with self.assertRaises(exception):
                    self.run_move(controller, 500,
                                  cancel_requested=lambda: fault == "cancel" and controller.move_packet)
                self.assertIn((0x0465, 0x0101), controller.packets)
