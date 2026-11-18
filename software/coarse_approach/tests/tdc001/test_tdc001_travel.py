"""Offline exercise of the real jog and two-end Home request paths."""

import struct
import unittest
from unittest.mock import Mock, patch

from coarse_approach.mechanisms.tdc001 import tdc001_apt as apt
from coarse_approach.mechanisms.tdc001 import tdc001_home as homing
from coarse_approach.mechanisms.tdc001 import tdc001_move as motion
from coarse_approach.mechanisms.tdc001 import tdc001_travel as travel
from tests.tdc001.test_tdc001_home import Controller


class TravelController(Controller):
    def __init__(self, position, *, top=0, bottom=1_250_000, switches=True):
        super().__init__(limits=(2, 0))
        self.position = position
        self.top = top
        self.bottom = bottom
        self.switches = switches
        self.distances = []
        self.velocities = []
        self.profile = (1, 0, 75, 164931)

    def status_payload(self):
        status = homing.ENABLED
        if self.state == "moving":
            status |= 0x20
        if self.switches and self.position == self.top:
            status |= homing.TOP_LIMIT
        if self.switches and self.position == self.bottom:
            status |= homing.BOTTOM_LIMIT
        return struct.pack("<HiHhI", 1, self.position, 0, 0, status)

    def write(self, packet):
        message, parameter, _, _ = apt.HEADER.unpack_from(packet)
        if message == 0x0414:
            self.reply(0x0415, struct.pack("<Hiii", *self.profile))
        elif message == 0x0413:
            self.profile = struct.unpack_from("<Hiii", packet, 6)
        elif message == 0x043B:
            self.reply(0x043C, struct.pack("<Hi", 1, 246))
        elif message in (0x0448, 0x0453):
            value, = struct.unpack_from("<i", packet, 8)
            distance = value - self.position if message == 0x0453 else value
            self.distances.append(distance)
            self.velocities.append(self.profile[3])
            self.target = min(self.bottom, max(self.top, self.position + distance))
            self.departing = True
            self.state = "moving"
        elif message == 0x0490:
            if self.state == "moving":
                remaining = self.target - self.position
                if self.departing and abs(remaining) > 1000:
                    self.position += 1000 if remaining > 0 else -1000
                    self.departing = False
                else:
                    self.position = self.target
                    self.state = "idle"
                    self.reply(0x0464, self.status_payload())
            self.reply(0x0491, self.status_payload())
        elif message == 0x0465:
            self.state = "idle"
            self.reply(0x0466, self.status_payload())
        else:
            super().write(packet)
            return
        self.packets.append((message, parameter))


class TravelTests(unittest.TestCase):
    def setUp(self):
        now = 0.0

        def advance(seconds):
            nonlocal now
            now += seconds

        for replacement in (patch.object(motion.time, "monotonic", lambda: now),
                            patch.object(motion.time, "sleep", advance)):
            replacement.start()
            self.addCleanup(replacement.stop)
        self.reached = Mock()
        self.callbacks = dict(cancel_requested=lambda: False, on_status=Mock(), on_limit=self.reached)

    def test_jog_limit_is_a_normal_result_and_connection_remains_usable(self):
        unit = TravelController(1_249_500)
        self.assertEqual(motion.move_stage(unit.read, unit.write, 2500, Mock(),
                                           bench=True, **self.callbacks), unit.bottom)
        self.reached.assert_called_once_with(homing.BOTTOM_LIMIT, unit.bottom)
        self.assertIn((0x0465, 0x0101), unit.packets)
        self.assertEqual(motion.move_stage(unit.read, unit.write, -2500, Mock(),
                                           bench=True, **self.callbacks), unit.bottom - 2500)
        self.assertEqual(unit.buffer, b"")

    def test_home_measures_both_ends_in_nearest_first_order(self):
        for start, first in ((25_000, homing.TOP_LIMIT), (1_225_000, homing.BOTTOM_LIMIT)):
            with self.subTest(start=start):
                unit = TravelController(start)
                self.reached.reset_mock()
                self.assertEqual(travel.home_both(unit.read, unit.write, 0, travel.NOMINAL_SPAN,
                                                  Mock(), **self.callbacks), (unit.top, unit.bottom))
                self.assertEqual([call.args[0] for call in self.reached.call_args_list],
                                 [first] * 4 + [homing.HARD_LIMITS ^ first] * 4)
                self.assertEqual(unit.profile[3], motion.MAX_VELOCITY)
                self.assertEqual(unit.velocities[-6:], [motion.SLOW_VELOCITY] * 6)

    def test_seek_stops_when_no_switch_asserts_before_the_travel_bound(self):
        unit = TravelController(500_000, switches=False)
        with self.assertRaisesRegex(RuntimeError, "without the expected limit"):
            travel.seek_end(unit.read, unit.write, homing.TOP_LIMIT, Mock(), **self.callbacks)
        self.assertGreater(len(unit.distances), 0)
        self.assertIn((0x0465, 0x0101), unit.packets)
        self.reached.assert_not_called()

    def test_home_rejects_implausible_switch_span(self):
        unit = TravelController(0, bottom=1_000_000)
        with self.assertRaisesRegex(RuntimeError, "outside the bench range"):
            travel.home_both(unit.read, unit.write, None, travel.NOMINAL_SPAN, Mock(), **self.callbacks)

    def test_continuous_seek_cancellation_requests_stop(self):
        unit = TravelController(500_000)
        with self.assertRaises(KeyboardInterrupt):
            travel.seek_end(unit.read, unit.write, homing.TOP_LIMIT, Mock(),
                            cancel_requested=lambda: bool(unit.distances),
                            on_status=Mock(), on_limit=self.reached)
        self.assertEqual(len(unit.distances), 1)
        self.assertGreater(abs(unit.distances[0]), motion.MAX_COUNTS)
        self.assertIn((0x0465, 0x0101), unit.packets)
        self.reached.assert_not_called()

    def test_millimetre_target_converts_using_the_homed_origin_and_span(self):
        unit = TravelController(100_000, top=-25_000, bottom=1_225_000)
        self.assertEqual(travel.move_to_mm(unit.read, unit.write, 25, unit.top, 1_250_000,
                                           Mock(), **self.callbacks), 600_000)
        self.assertIn((0x0453, 6), unit.packets)
        self.assertEqual(unit.velocities, [motion.MAX_VELOCITY])
        for invalid in (-1, 51, float("nan"), float("inf")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                travel.move_to_mm(unit.read, unit.write, invalid, unit.top, 1_250_000,
                                  Mock(), **self.callbacks)
        with self.assertRaisesRegex(ValueError, "Home both ends"):
            travel.move_to_mm(unit.read, unit.write, 25, None, 1_250_000, Mock(), **self.callbacks)

    def test_referenced_jog_is_clipped_without_slowing(self):
        unit = TravelController(1_230_000)
        self.assertEqual(travel.jog_within_travel(unit.read, unit.write, 50_000, 0, unit.bottom,
                                                 Mock(), **self.callbacks), unit.bottom)
        self.assertEqual(unit.velocities, [motion.MAX_VELOCITY])
        self.assertEqual(unit.profile[3], motion.MAX_VELOCITY)
        self.assertEqual(unit.distances, [20_000])

    def test_cancel_during_slow_home_touch_restores_velocity_after_stop(self):
        unit = TravelController(0)
        with self.assertRaises(KeyboardInterrupt):
            travel.tap_end(unit.read, unit.write, homing.TOP_LIMIT, Mock(),
                           cancel_requested=lambda: bool(unit.distances),
                           on_status=Mock(), on_limit=Mock())
        self.assertIn((0x0465, 0x0101), unit.packets)
        self.assertEqual(unit.profile[3], motion.MAX_VELOCITY)

    def test_unknown_negative_position_uses_fast_initial_home_search(self):
        unit = TravelController(-51_518, top=-1_285_000, bottom=-1500)
        self.assertEqual(travel.home_both(unit.read, unit.write, None, travel.NOMINAL_SPAN,
                                          Mock(), **self.callbacks), (unit.top, unit.bottom))
        self.assertEqual(unit.velocities[0], motion.MAX_VELOCITY)
        self.assertEqual(unit.distances[0], -homing.BENCH_HOME_TRAVEL)
        self.assertEqual(unit.velocities[1:7], [motion.SLOW_VELOCITY] * 6)

    def test_selected_speed_applies_to_endpoints_targets_and_jogs(self):
        for percent in (10, 50, 100):
            for kind in ("top", "bottom", "target", "jog", "unreferenced jog"):
                with self.subTest(percent=percent, kind=kind):
                    unit = TravelController(500_000)
                    motion.set_travel_speed(unit.read, unit.write, percent, Mock())
                    selected = motion.MAX_VELOCITY * percent // 100
                    self.assertEqual(unit.profile, (1, 0, 75, selected))
                    if kind in ("top", "bottom"):
                        travel.move_to_mm(unit.read, unit.write, 0 if kind == "top" else 50,
                                          0, unit.bottom, Mock(), **self.callbacks)
                    elif kind == "target":
                        travel.move_to_mm(unit.read, unit.write, 25, 0, unit.bottom, Mock(), **self.callbacks)
                    elif kind == "jog":
                        travel.jog_within_travel(unit.read, unit.write, 50_000, 0, unit.bottom,
                                                 Mock(), **self.callbacks)
                    else:
                        motion.move_stage(unit.read, unit.write, 50_000, Mock(), bench=True,
                                          operation_deadline=travel.travel_deadline(unit.read, unit.write, Mock()),
                                          **self.callbacks)
                    self.assertEqual(unit.velocities, [selected])
                    self.assertEqual(unit.profile, (1, 0, 75, selected))

    def test_home_at_selected_speed_restores_profile_between_slow_ends(self):
        for percent in (10, 50, 100):
            with self.subTest(percent=percent):
                unit = TravelController(500_000)
                motion.set_travel_speed(unit.read, unit.write, percent, Mock())
                selected = unit.profile[3]
                travel.home_both(unit.read, unit.write, 0, unit.bottom, Mock(), **self.callbacks)
                self.assertEqual(unit.velocities[0], selected)
                self.assertEqual(unit.velocities[1:8], [motion.SLOW_VELOCITY] * 7)
                self.assertEqual(unit.velocities[8], selected)
                self.assertEqual(unit.velocities[-7:], [motion.SLOW_VELOCITY] * 7)
                self.assertEqual(unit.profile, (1, 0, 75, selected))

    def test_ten_percent_traverse_can_run_longer_than_the_old_deadline(self):
        unit = TravelController(500_000)
        motion.set_travel_speed(unit.read, unit.write, 10, Mock())
        started = motion.time.monotonic()
        advance = motion.time.sleep
        def gradual_status(packet):
            if apt.HEADER.unpack_from(packet)[0] == 0x0490 and unit.state == "moving":
                unit.position = min(unit.target, 500_000 + int((motion.time.monotonic() - started) * 740))
                if unit.position == unit.target:
                    unit.state = "idle"
                    unit.reply(0x0464, unit.status_payload())
                unit.reply(0x0491, unit.status_payload())
            else:
                unit.write(packet)
        with patch.object(motion.time, "sleep", lambda seconds: advance(30 if unit.state == "moving" else seconds)):
            self.assertEqual(travel.move_to_mm(unit.read, gradual_status, 50, 0, unit.bottom,
                                               Mock(), **self.callbacks), unit.bottom)
        self.assertGreater(motion.time.monotonic() - started, 1000)

    def test_speed_rejects_invalid_values_moving_and_failed_readback(self):
        unit = TravelController(500_000)
        unit.profile = (1, 0, 40, motion.MAX_VELOCITY)
        motion.set_travel_speed(unit.read, unit.write, 50, Mock())
        self.assertEqual(unit.profile, (1, 0, 40, motion.MAX_VELOCITY // 2))
        unit.packets.clear()
        for percent in (0, 15, 110, True, 50.0):
            with self.subTest(percent=percent), self.assertRaises(ValueError):
                motion.set_travel_speed(unit.read, unit.write, percent, Mock())
        unit.state = "moving"
        unit.target = unit.position + 50_000
        unit.departing = True
        with self.assertRaisesRegex(RuntimeError, "stationary"):
            motion.set_travel_speed(unit.read, unit.write, 50, Mock())
        self.assertNotIn((0x0413, 14), unit.packets)
        unit.state = "idle"
        def ignore_setting(packet):
            if apt.HEADER.unpack_from(packet)[0] != 0x0413:
                unit.write(packet)
        with self.assertRaisesRegex(RuntimeError, "readback"):
            motion.set_travel_speed(unit.read, ignore_setting, 100, Mock())

    def test_slow_home_timeout_and_unexpected_limit_stop_and_restore(self):
        for failure in ("timeout", "unexpected limit"):
            with self.subTest(failure=failure):
                unit = TravelController(0)
                def faulty_status(packet):
                    if apt.HEADER.unpack_from(packet)[0] == 0x0490 and unit.state == "moving":
                        if failure == "timeout":
                            unit.position = 1000
                            unit.reply(0x0491, unit.status_payload())
                        else:
                            unit.position = 1000
                            unit.reply(0x0491, struct.pack("<HiHhI", 1, unit.position, 0, 0,
                                                         homing.ENABLED | homing.MOVING | homing.BOTTOM_LIMIT))
                    else:
                        unit.write(packet)
                with self.assertRaises(TimeoutError if failure == "timeout" else RuntimeError):
                    travel.tap_end(unit.read, faulty_status, homing.TOP_LIMIT, Mock(), **self.callbacks)
                self.assertIn((0x0465, 0x0101), unit.packets)
                self.assertEqual(unit.profile[3], motion.MAX_VELOCITY)

    def test_home_rejects_inconsistent_taps(self):
        unit = TravelController(0)
        contacts = iter((0, 0, 1500))
        def changing_switch(packet):
            if apt.HEADER.unpack_from(packet)[0] == 0x0448 and struct.unpack_from("<i", packet, 8)[0] < 0:
                unit.top = next(contacts)
            unit.write(packet)
        with self.assertRaisesRegex(RuntimeError, "varied"):
            travel.tap_end(unit.read, changing_switch, homing.TOP_LIMIT, Mock(), **self.callbacks)
        self.assertEqual(unit.profile[3], motion.MAX_VELOCITY)

    def test_home_restore_failure_is_an_error(self):
        unit = TravelController(0)
        def ignore_restore(packet):
            if apt.HEADER.unpack_from(packet)[0] == 0x0413 and struct.unpack_from("<i", packet, 16)[0] == motion.MAX_VELOCITY:
                return
            unit.write(packet)
        with self.assertRaisesRegex(RuntimeError, "could not be restored"):
            travel.tap_end(unit.read, ignore_restore, homing.TOP_LIMIT, Mock(), **self.callbacks)

    def test_communication_failure_during_tap_stops_and_restores(self):
        unit = TravelController(0)
        failed = False
        def broken_status(packet):
            nonlocal failed
            if apt.HEADER.unpack_from(packet)[0] == 0x0490 and unit.state == "moving" and not failed:
                failed = True
                raise OSError("simulated USB failure")
            unit.write(packet)
        with self.assertRaisesRegex(OSError, "USB failure"):
            travel.tap_end(unit.read, broken_status, homing.TOP_LIMIT, Mock(), **self.callbacks)
        self.assertIn((0x0465, 0x0101), unit.packets)
        self.assertEqual(unit.profile[3], motion.MAX_VELOCITY)

    def test_three_distinct_taps_are_averaged(self):
        unit = TravelController(0)
        contacts = iter((0, 30, 60))
        write = unit.write

        def varied_contact(packet):
            if apt.HEADER.unpack_from(packet)[0] == 0x0448:
                distance, = struct.unpack_from("<i", packet, 8)
                if distance < 0:
                    unit.top = next(contacts)
            write(packet)

        result = travel.tap_end(unit.read, varied_contact, homing.TOP_LIMIT, Mock(), **self.callbacks)
        self.assertEqual(result, 30)
        self.assertEqual([call.args[1] for call in self.reached.call_args_list], [0, 30, 60])
        self.assertEqual(unit.profile[3], motion.MAX_VELOCITY)

    def test_continuous_seek_timeout_requests_stop(self):
        unit = TravelController(500_000)
        write = unit.write

        def no_progress(packet):
            if apt.HEADER.unpack_from(packet)[0] == 0x0490 and unit.state == "moving":
                unit.reply(0x0491, unit.status_payload())
            else:
                write(packet)

        with patch.object(travel, "SEEK_TIMEOUT_S", 0.3):
            with self.assertRaises(TimeoutError):
                travel.seek_end(unit.read, no_progress, homing.TOP_LIMIT, Mock(), **self.callbacks)
        self.assertIn((0x0465, 0x0101), unit.packets)
        self.reached.assert_not_called()
