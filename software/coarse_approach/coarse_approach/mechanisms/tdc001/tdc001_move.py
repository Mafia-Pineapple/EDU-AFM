"""One bounded relative move for the bench TDC001."""

from contextlib import contextmanager
import struct
import time

from . import tdc001_apt as apt
from .tdc001_home import (
    BENCH_HOME_TRAVEL, BENCH_RELEASE_TIMEOUT, BENCH_RELEASE_TRAVEL, BOTTOM_LIMIT, HARD_LIMITS, MOVING,
    POLL_SECONDS, TOP_LIMIT, check_limit_modes, check_status, parameters, send_packet, stop_motion,
)


MIN_COUNTS = 100
MAX_COUNTS = 50_000
POSITION_TOLERANCE = 16
MAX_ACCELERATION = 75
MAX_VELOCITY = 164931
MAX_BACKLASH = 246
MAX_MOVE_TIMEOUT_S = 60
SERVO_SAMPLE_S = 2048 / 6_000_000
SLOW_VELOCITY = MAX_VELOCITY // 10


def velocity_settings(read, write, log):
    velocity = apt.query(read, write, (0x0414, 0x0415, 1, 14), log)
    settings = struct.unpack("<Hiii", velocity)
    channel, minimum, acceleration, maximum = settings
    if channel != 1 or minimum != 0 or not (0 < acceleration <= MAX_ACCELERATION
                                            and 0 < maximum <= MAX_VELOCITY):
        raise RuntimeError(f"Velocity settings exceed the bench allowance: {settings}.")
    return settings


def set_travel_speed(read, write, percent, log):
    if type(percent) is not int or percent not in range(10, 101, 10):
        raise ValueError("Travel speed must be 10–100% in steps of 10%.")
    original = velocity_settings(read, write, log)
    _, status = apt.read_status(read, write, log)
    check_status(status, bench=True)
    if status & MOVING:
        raise RuntimeError("The stage must be stationary before changing travel speed.")
    selected = (*original[:3], MAX_VELOCITY * percent // 100)
    if selected != original:
        send_packet(write, log, 0x0413, payload=struct.pack("<Hiii", *selected))
        if velocity_settings(read, write, log) != selected:
            raise RuntimeError("Travel speed settings did not match the controller readback.")
    log(f"Travel speed {percent}%, raw velocity {selected[3]}.")


@contextmanager
def slow_approach(read, write, log):
    original = velocity_settings(read, write, log)
    slow = (*original[:3], min(original[3], SLOW_VELOCITY))
    if slow == original:
        yield
        return
    _, status = apt.read_status(read, write, log)
    check_status(status, bench=True)
    if status & MOVING:
        raise RuntimeError("The stage must be stationary before changing approach speed.")
    try:
        send_packet(write, log, 0x0413, payload=struct.pack("<Hiii", *slow))
        if velocity_settings(read, write, log) != slow:
            raise RuntimeError("Slow approach settings did not match the controller readback.")
        log(f"Slow approach active, raw velocity {slow[3]}.")
        yield
    finally:
        _, status = apt.read_status(read, write, log)
        if status & MOVING:
            raise RuntimeError("Stage is still moving. Approach speed was left unchanged.")
        send_packet(write, log, 0x0413, payload=struct.pack("<Hiii", *original))
        if velocity_settings(read, write, log) != original:
            raise RuntimeError("Original velocity settings could not be restored.")
        log("Original velocity settings restored.")


class VerifiedStop(KeyboardInterrupt):
    def __init__(self, reading):
        self.reading = reading


def move_stage(read, write, displacement, log, *, cancel_requested, on_status, bench=False,
               on_limit=None, operation_deadline=None, seek_limit=False, target_counts=None,
               soft_bounds=None):
    positioning = target_counts is not None
    if (seek_limit or positioning) and (not bench or on_limit is None or operation_deadline is None):
        raise ValueError("A travel move requires the bench checks, a limit callback and a deadline.")
    if positioning and (type(target_counts) is not int or not -(1 << 31) <= target_counts < (1 << 31)):
        raise ValueError("Target is outside the encoder counter range.")
    maximum_distance = BENCH_HOME_TRAVEL if seek_limit or positioning else MAX_COUNTS
    if not positioning and not MIN_COUNTS <= abs(displacement) <= maximum_distance:
        raise ValueError(f"Move magnitude must be {MIN_COUNTS}–{maximum_distance} counts.")
    _, limits = parameters(read, write, log)
    check_limit_modes(limits, bench=bench)
    _, minimum, acceleration, maximum = velocity_settings(read, write, log)
    backlash = apt.query(read, write, (0x043B, 0x043C, 1, 6), log)
    channel, compensation = struct.unpack("<Hi", backlash)
    if channel != 1 or not 0 <= compensation <= MAX_BACKLASH:
        raise RuntimeError(f"Backlash compensation exceeds the bench allowance: {compensation} counts.")

    start, status = apt.read_status(read, write, log)
    on_status(start, status)
    check_status(status, bench=bench)
    release_limit = status & HARD_LIMITS
    if status & MOVING or release_limit == HARD_LIMITS or (release_limit and not bench):
        raise RuntimeError("Start stationary with both hardware limits clear.")
    if positioning:
        displacement = target_counts - start
        if abs(displacement) > maximum_distance:
            raise RuntimeError("The target is outside the allowed encoder travel.")
        if soft_bounds is not None and not soft_bounds[0] <= target_counts <= soft_bounds[1]:
            raise ValueError("The requested target is outside the homed travel.")
        if abs(displacement) <= POSITION_TOLERANCE:
            if cancel_requested():
                raise KeyboardInterrupt
            log(f"Already within {POSITION_TOLERANCE} counts of target {target_counts}.")
            return start
    distance = abs(displacement)
    toward_limit = BOTTOM_LIMIT if displacement > 0 else TOP_LIMIT
    # Convert the controller's fixed-point profile to counts per second and counts per second squared.
    speed = maximum / (65536 * SERVO_SAMPLE_S)
    accel = acceleration / (65536 * SERVO_SAMPLE_S ** 2)
    timeout = max(6, (distance + 2 * compensation) / speed + 2 * speed / accel + 3)
    if timeout > MAX_MOVE_TIMEOUT_S and not (
        seek_limit or positioning or (bench and on_limit is not None and operation_deadline is not None)
    ):
        raise RuntimeError("The configured speed and acceleration require a smaller step.")
    if release_limit & toward_limit:
        raise RuntimeError("That move points toward the active limit. Choose the opposite sign.")
    target = start + displacement
    if soft_bounds is not None:
        low, high = soft_bounds
        if not low <= target <= high:
            raise ValueError("The requested target is outside the homed travel.")
        allowed_low, allowed_high = min(low, start), max(high, start)
    if not -(1 << 31) <= target < (1 << 31):
        raise RuntimeError("Target is outside the encoder counter range.")
    log(f"{'Absolute' if positioning else 'Relative'} move {displacement:+d} counts, target {target}; "
        f"raw velocity {maximum}, acceleration {acceleration}, backlash {compensation} counts; "
        f"timeout {timeout:.1f}s.")
    if cancel_requested():
        raise KeyboardInterrupt

    finished = False
    interrupted = None

    def event(message):
        nonlocal finished, interrupted
        if message == 0x0464:
            finished = True
        else:
            interrupted = message

    next_ack = time.monotonic()
    if operation_deadline is not None and next_ack >= operation_deadline:
        raise TimeoutError("The end seek exceeded its time allowance.")
    deadline = next_ack + timeout
    if operation_deadline is not None:
        deadline = min(deadline, operation_deadline)
    release_deadline = next_ack + BENCH_RELEASE_TIMEOUT
    margin = compensation + POSITION_TOLERANCE
    direction = 1 if displacement > 0 else -1
    try:
        send_packet(write, log, 0x0453 if positioning else 0x0448,
                    payload=struct.pack("<Hi", 1, target if positioning else displacement))
        while time.monotonic() < deadline:
            if cancel_requested():
                raise KeyboardInterrupt
            if time.monotonic() >= next_ack:
                send_packet(write, log, 0x0492, 0)
                next_ack = time.monotonic() + 0.75
            position, status = apt.read_status(read, write, log, on_motion_event=event)
            on_status(position, status)
            if cancel_requested():
                raise KeyboardInterrupt
            sampled_at = time.monotonic()
            if sampled_at >= deadline:
                break
            check_status(status, bench=bench)
            flags = status & HARD_LIMITS
            progress = (position - start) * direction
            if not -POSITION_TOLERANCE <= progress <= distance + margin:
                raise RuntimeError("Encoder moved outside the allowed direction or travel.")
            if soft_bounds is not None and not (
                allowed_low - POSITION_TOLERANCE <= position <= allowed_high + POSITION_TOLERANCE
            ):
                raise RuntimeError("Encoder passed the homed travel boundary.")
            if on_limit is not None and flags == toward_limit and not release_limit and interrupted != 0x0444:
                position, status = stop_motion(read, write, log)
                check_status(status, bench=bench)
                if status & (HARD_LIMITS ^ toward_limit):
                    raise RuntimeError("A different limit became active while stopping.")
                if not -POSITION_TOLERANCE <= (position - start) * direction <= distance + margin:
                    raise RuntimeError("Encoder travelled outside the allowed distance while stopping.")
                if soft_bounds is not None and not (
                    allowed_low - POSITION_TOLERANCE <= position <= allowed_high + POSITION_TOLERANCE
                ):
                    raise RuntimeError("The stage stopped beyond the homed travel boundary.")
                on_status(position, status)
                on_limit(toward_limit, position)
                return position
            if interrupted is not None:
                raise RuntimeError("Controller reported another motion event during the move.")
            if flags & ~release_limit:
                raise RuntimeError("A hardware limit became active during the move.")
            if release_limit and (sampled_at >= release_deadline or progress > BENCH_RELEASE_TRAVEL):
                raise RuntimeError("The starting limit did not clear within the retreat allowance.")
            if release_limit and not flags:
                release_limit = 0
                log(f"Starting limit released at {position} counts.")
            if finished and not status & MOVING:
                if seek_limit:
                    raise RuntimeError("The end seek finished without the expected limit switch.")
                if abs(position - target) > POSITION_TOLERANCE:
                    raise RuntimeError(f"Move ended at {position} counts, outside target {target}.")
                if release_limit:
                    log("The step finished with the starting limit still active.")
                log(f"Move complete at {position} counts.")
                return position
            time.sleep(POLL_SECONDS)
        raise TimeoutError("Relative move exceeded the time allowance.")
    except BaseException as cause:
        try:
            reading = stop_motion(read, write, log)
        except (OSError, RuntimeError, KeyboardInterrupt) as exc:
            log(f"STOP could not be verified: {exc}. CUT POWER if the stage is moving.")
            raise RuntimeError("The controller did not confirm Stop.") from exc
        if isinstance(cause, KeyboardInterrupt):
            raise VerifiedStop(reading) from cause
        raise
