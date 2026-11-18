"""End-to-end travel and nominal position scale for the measured MTS50 bench."""

import math
import time

from . import tdc001_apt as apt
from .tdc001_home import (
    BENCH_HOME, BENCH_HOME_TRAVEL, BOTTOM_LIMIT, HARD_LIMITS, HOMED, MOVING, TOP_LIMIT, check_status,
)
from .tdc001_move import MAX_VELOCITY, POSITION_TOLERANCE, move_stage, slow_approach, velocity_settings


NOMINAL_MM = 50
NOMINAL_SPAN = 24_576 * NOMINAL_MM
MIN_SPAN = 1_100_000
MAX_SPAN = 1_310_000
SEEK_TIMEOUT_S = 360
END_NAME = {TOP_LIMIT: "top", BOTTOM_LIMIT: "bottom"}
APPROACH_COUNTS = 12_000
RETRACT_COUNTS = 4_000
HOME_TAPS = 3
MAX_TAP_SPREAD = 1000


def travel_deadline(read, write, log):
    speed = velocity_settings(read, write, log)[3]
    return time.monotonic() + SEEK_TIMEOUT_S * MAX_VELOCITY / speed


def nearest_end(position, status, top, span):
    flags = status & HARD_LIMITS
    if flags in END_NAME:
        return flags
    if top is None:
        top = -BENCH_HOME[4] if status & HOMED else 0
    return TOP_LIMIT if abs(position - top) <= abs(position - top - span) else BOTTOM_LIMIT


def seek_end(read, write, end, log, *, cancel_requested, on_status, on_limit,
             top=None, span=NOMINAL_SPAN, home_approach=False):
    if end not in END_NAME:
        raise ValueError("Select the top or bottom limit.")
    deadline = travel_deadline(read, write, log)
    direction = -1 if end == TOP_LIMIT else 1
    if cancel_requested():
        raise KeyboardInterrupt
    position, status = apt.read_status(read, write, log)
    on_status(position, status)
    check_status(status, bench=True)
    if status & MOVING or status & HARD_LIMITS == HARD_LIMITS:
        raise RuntimeError("An end seek requires a stationary stage with consistent limit flags.")
    if status & end:
        on_limit(end, position)
        return position
    if top is None and status & BOTTOM_LIMIT:
        top = position - span
    elif top is None and status & TOP_LIMIT:
        top = position
    if not home_approach or top is None:
        log(f"Locating {END_NAME[end]} switch at the selected travel speed.")
        return move_stage(
            read, write, direction * BENCH_HOME_TRAVEL, log, cancel_requested=cancel_requested,
            on_status=on_status, on_limit=on_limit, bench=True, operation_deadline=deadline, seek_limit=True,
        )
    edge = top if end == TOP_LIMIT else top + span
    approach = edge - direction * APPROACH_COUNTS
    hit = []

    def reached(flag, count):
        hit.append(count)
        on_limit(flag, count)

    if (approach - position) * direction > POSITION_TOLERANCE:
        move_stage(read, write, None, log, target_counts=approach, bench=True,
                   cancel_requested=cancel_requested, on_status=on_status, on_limit=reached,
                   operation_deadline=deadline)
        if hit:
            return hit[0]
    log(f"Slowing for the final approach to {END_NAME[end]}.")
    with slow_approach(read, write, log):
        return move_stage(
            read, write, direction * BENCH_HOME_TRAVEL, log, cancel_requested=cancel_requested,
            on_status=on_status, on_limit=on_limit, bench=True, operation_deadline=deadline, seek_limit=True,
        )


def tap_end(read, write, end, log, *, cancel_requested, on_status, on_limit):
    direction = -1 if end == TOP_LIMIT else 1
    taps = []
    with slow_approach(read, write, log):
        for index in range(HOME_TAPS):
            log(f"Home tap {index + 1}/{HOME_TAPS} at {END_NAME[end]}.")
            move_stage(read, write, -direction * RETRACT_COUNTS, log, bench=True,
                       cancel_requested=cancel_requested, on_status=on_status, on_limit=on_limit)
            position, status = apt.read_status(read, write, log)
            if status & HARD_LIMITS:
                raise RuntimeError("The switch did not release before the next Home tap.")
            count = move_stage(
                read, write, direction * APPROACH_COUNTS, log, bench=True, seek_limit=True,
                cancel_requested=cancel_requested, on_status=on_status, on_limit=on_limit,
                operation_deadline=time.monotonic() + 45,
            )
            taps.append(count)
    spread = max(taps) - min(taps)
    if spread > MAX_TAP_SPREAD:
        raise RuntimeError(f"The {END_NAME[end]} Home taps varied by {spread} counts.")
    average = round(sum(taps) / len(taps))
    log(f"{END_NAME[end].title()} taps {taps}; average {average}, spread {spread} counts.")
    return average


def home_both(read, write, top, span, log, *, cancel_requested, on_status, on_limit):
    position, status = apt.read_status(read, write, log)
    first = nearest_end(position, status, top, span)
    log(f"Home: seeking {END_NAME[first]} first, then {END_NAME[HARD_LIMITS ^ first]}.")
    endpoints = {}
    for end in (first, HARD_LIMITS ^ first):
        seek_end(read, write, end, log, cancel_requested=cancel_requested,
                 on_status=on_status, on_limit=on_limit, top=top, span=span, home_approach=True)
        endpoints[end] = tap_end(read, write, end, log, cancel_requested=cancel_requested,
                                 on_status=on_status, on_limit=on_limit)
        if end == TOP_LIMIT:
            top = endpoints[end]
        else:
            top = endpoints[end] - span
    top, bottom = endpoints[TOP_LIMIT], endpoints[BOTTOM_LIMIT]
    if not MIN_SPAN <= bottom - top <= MAX_SPAN:
        raise RuntimeError(f"Measured switch span {bottom - top:,} counts is outside the bench range.")
    log(f"Home complete: top {top}, bottom {bottom}, span {bottom - top} counts over nominal 50 mm.")
    return top, bottom


def move_to_mm(read, write, goal_mm, top, span, log, *, cancel_requested, on_status, on_limit):
    if type(top) is not int or type(span) is not int or not MIN_SPAN <= span <= MAX_SPAN:
        raise ValueError("Home both ends in this connection before using a millimetre target.")
    if not math.isfinite(goal_mm) or not 0 <= goal_mm <= NOMINAL_MM:
        raise ValueError(f"Enter a target between 0 and {NOMINAL_MM} mm.")
    target = top + round(goal_mm * span / NOMINAL_MM)
    log(f"Requested position {goal_mm:g} nominal mm from top, absolute encoder target {target} counts.")
    return move_within_travel(read, write, target, top, span, log, cancel_requested=cancel_requested,
                              on_status=on_status, on_limit=on_limit)


def move_within_travel(read, write, target, top, span, log, *, cancel_requested, on_status, on_limit):
    bottom = top + span
    if not top <= target <= bottom:
        raise ValueError("The requested position is outside the homed travel.")
    position, status = apt.read_status(read, write, log)
    on_status(position, status)
    deadline = travel_deadline(read, write, log)
    callbacks = dict(bench=True, cancel_requested=cancel_requested, on_status=on_status,
                     on_limit=on_limit, operation_deadline=deadline, soft_bounds=(top, bottom))
    return move_stage(read, write, None, log, target_counts=target, **callbacks)


def jog_within_travel(read, write, displacement, top, span, log, *, cancel_requested, on_status, on_limit):
    position, status = apt.read_status(read, write, log)
    on_status(position, status)
    target = max(top, min(top + span, position + displacement))
    if target != position + displacement:
        log("Jog shortened to the homed travel boundary.")
    return move_within_travel(read, write, target, top, span, log,
                              cancel_requested=cancel_requested, on_status=on_status, on_limit=on_limit)
