"""Inspect and home the bench TDC001 using its native limit-switch routine."""

import argparse
from datetime import datetime, timezone
from pathlib import Path
import struct
import subprocess
import sys
import time

from . import tdc001_apt as apt
from .read_tdc001 import USB_SERIAL, require_kinesis_closed


HOME_PARAMS = 0x0441, 0x0442, 1, 14
LIMIT_PARAMS = 0x0424, 0x0425, 1, 16
STATUS_BITS = 0x0429, 0x042A, 1, 6
HOME_FIELDS = struct.Struct("<HHHII")
LIMIT_FIELDS = struct.Struct("<HHHiiH")
END = {"forward": (1, 4, 0x01), "reverse": (2, 1, 0x02)}
HARD_LIMITS = 0x03
MOVING = 0x02F0
HOMED = 0x0400
ENABLED = 0x80000000
# Treat the previously observed, unresolved 0x4000 bit as a motion inhibit.
INHIBIT = 0x01004000
BENCH_FAULTS = 0x41000000
BENCH_IDENTITY = ("TDC001", 0x83000001, 0x00010007)
BENCH_HOME = (1, 2, 1, 137439, 24576)
BENCH_HOME_TIMEOUT = 275
BENCH_HOME_TRAVEL = 1320000
BENCH_RELEASE_TIMEOUT = 6
BENCH_RELEASE_TRAVEL = 4000
TOP_LIMIT = 0x01
BOTTOM_LIMIT = 0x02
BENCH_HOME_VELOCITY_CEILING = 137439
POLL_SECONDS = 0.1


def parameters(read, write, log):
    home = HOME_FIELDS.unpack(apt.query(read, write, HOME_PARAMS, log))
    limits = LIMIT_FIELDS.unpack(apt.query(read, write, LIMIT_PARAMS, log))
    if home[0] != 1 or limits[0] != 1:
        raise RuntimeError("Home and limit parameters must belong to channel 1.")
    log(f"Home direction={home[1]} switch={home[2]} velocity_raw={home[3]} "
        f"offset_counts={home[4]}")
    log(f"Hard-limit modes CW=0x{limits[1]:02X} CCW=0x{limits[2]:02X}; "
        f"reported soft-limit mode={limits[5]}")
    return home, limits


def inspect_stage(read, write, samples, log):
    parameters(read, write, log)
    channel, bits = struct.unpack("<HI", apt.query(read, write, STATUS_BITS, log))
    if channel != 1:
        raise RuntimeError(f"Expected status for channel 1, received {channel}.")
    log(f"Status-only reply=0x{bits:08X}")
    previous = bits & HARD_LIMITS
    observed = {previous}
    for index in range(samples):
        if index:
            time.sleep(0.25)
        position, status = apt.read_status(read, write, log)
        flags = status & HARD_LIMITS
        log(f"Position={position} counts status=0x{status:08X} "
            f"forward-limit={bool(flags & 1)} reverse-limit={bool(flags & 2)} "
            f"motion-inhibit={bool(status & INHIBIT)}")
        if flags != previous:
            log(f"Limit flags changed 0x{previous:02X} -> 0x{flags:02X} at {position} counts.")
        observed.add(flags)
        previous = flags
    log(f"Observed limit flags: {', '.join(f'0x{flags:02X}' for flags in sorted(observed))}.")


def check_status(status, *, bench=False):
    # This unit asserted 0x4000 while idle and during successful Kinesis homing.
    if status & (BENCH_FAULTS if bench else INHIBIT):
        raise RuntimeError(f"Status 0x{status:08X} has a motion inhibit bit set.")
    if not status & ENABLED:
        raise RuntimeError("The controller reports the channel is disabled.")


def check_limit_modes(limits, *, bench=False):
    cw, ccw = limits[1:3]
    if bench:
        # The physical bottom switch asserted and stopped manual travel with CCW=0.
        valid = (cw, ccw) in {(2, 0), (2, 2)}
    else:
        valid = cw in {2, 3, 0x82, 0x83} and ccw in {2, 3, 0x82, 0x83} and not (cw ^ ccw) & 0x80
    if not valid:
        raise RuntimeError("Both hardware limit inputs must be configured for normal stopping "
                           f"before motion (CW=0x{limits[1]:02X}, CCW=0x{limits[2]:02X}).")


def send_packet(write, log, message, parameter=1, payload=b""):
    if payload:
        header = apt.HEADER.pack(message, len(payload), apt.CONTROLLER | 0x80, apt.HOST)
    else:
        header = apt.HEADER.pack(message, parameter, apt.CONTROLLER, apt.HOST)
    packet = header + payload
    log(f"APT TX {packet.hex(' ')}")
    write(packet)


def stop_motion(read, write, log):
    log("Sending immediate STOP. Be ready to cut power if the stage keeps moving.")
    send_packet(write, log, 0x0465, 0x0101)
    deadline = time.monotonic() + 2
    previous = None
    while time.monotonic() < deadline:
        position, status = apt.read_status(read, write, log)
        log(f"Position={position} counts status=0x{status:08X}")
        if not status & MOVING and position == previous:
            log("Controller reports idle after STOP.")
            return position, status
        previous = position if not status & MOVING else None
        time.sleep(POLL_SECONDS)
    raise RuntimeError("Controller did not confirm idle after STOP.")


def home_stage(read, write, end, timeout_s, max_travel_counts, confirm, log, *,
               release_timeout_s=None, release_travel_counts=None, cancel_requested=None,
               on_status=None, bench=False):
    allow_release = release_timeout_s is not None or release_travel_counts is not None
    if allow_release and (
        release_timeout_s is None or not 0 < release_timeout_s < timeout_s
        or release_travel_counts is None or not 0 < release_travel_counts < max_travel_counts
    ):
        raise ValueError("Set both release bounds positive and below the overall home bounds.")

    def command(message, parameter=1):
        send_packet(write, log, message, parameter)

    def set_home(values):
        send_packet(write, log, 0x0440, payload=HOME_FIELDS.pack(*values))
        if HOME_FIELDS.unpack(apt.query(read, write, HOME_PARAMS, log)) != values:
            raise RuntimeError("Controller readback does not match the requested homing settings.")

    def get_status(on_event=None):
        position, status = apt.read_status(read, write, log, on_motion_event=on_event)
        log(f"Position={position} counts status=0x{status:08X}")
        if on_status is not None:
            on_status(position, status)
        return position, status

    def check_cancelled():
        if cancel_requested is not None and cancel_requested():
            raise KeyboardInterrupt

    def idle_position():
        position, status = get_status()
        check_status(status, bench=bench)
        if status & MOVING:
            raise RuntimeError("Start with the stage stationary.")
        if status & selected_bit:
            raise RuntimeError("The selected home limit must be clear before starting.")
        on_opposite = bool(status & opposite_bit)
        if on_opposite and not allow_release:
            raise RuntimeError("Start with the opposite limit clear or specify both release bounds.")
        return position, on_opposite

    direction, switch, selected_bit = (2, 1, TOP_LIMIT) if bench else END[end]
    opposite_bit = HARD_LIMITS ^ selected_bit
    original, limits = parameters(read, write, log)
    check_limit_modes(limits, bench=bench)
    if bench and original != BENCH_HOME:
        raise RuntimeError("Saved Home settings differ from the bench setup. Recheck them before homing.")
    if not 0 < original[3] <= BENCH_HOME_VELOCITY_CEILING:
        raise RuntimeError(f"Raw homing velocity {original[3]} is outside the bench allowance.")
    if not 0 < original[4] < max_travel_counts:
        raise RuntimeError("The configured home offset must fit inside the travel allowance.")
    _, started_on_opposite = idle_position()
    log(f"Proposed {end} home: switch={switch}, timeout={timeout_s}s, "
        f"travel allowance={max_travel_counts} counts.")
    if started_on_opposite:
        log(f"Opposite switch is active. Release allowance: {release_timeout_s}s, "
            f"{release_travel_counts} counts.")
    confirm()
    check_cancelled()
    requested = (1, direction, switch, *original[3:])
    changed = requested != original
    idle_confirmed = True
    try:
        if changed:
            set_home(requested)
        previous, releasing = idle_position()
        if releasing and not started_on_opposite:
            raise RuntimeError("Opposite hardware limit became active before homing started.")
        check_cancelled()
        finished = False
        motion_error = None
        seen_selected = False
        travelled = 0
        idle_home_position = None
        origin = previous
        rebased = False
        backoff_deadline = None

        def event(message):
            nonlocal finished, motion_error
            if message == 0x0466:
                motion_error = "Controller stopped before homing completed."
            elif message == 0x0464:
                motion_error = "Controller reported a separate move completion during homing."
            else:
                finished = True

        idle_confirmed = False
        try:
            started_at = time.monotonic()
            deadline = started_at + timeout_s
            release_deadline = started_at + release_timeout_s if releasing else None
            previous_sample = started_at
            command(0x0443)
            next_ack = time.monotonic()
            while time.monotonic() < deadline:
                check_cancelled()
                if releasing and time.monotonic() >= release_deadline:
                    raise TimeoutError("Opposite hardware limit release exceeded its time allowance.")
                if time.monotonic() >= next_ack:
                    command(0x0492, 0)
                    next_ack = time.monotonic() + 0.75
                position, status = get_status(event)
                if motion_error is not None:
                    raise RuntimeError(motion_error)
                check_cancelled()
                sampled_at = time.monotonic()
                if sampled_at >= deadline:
                    raise TimeoutError("Homing exceeded its time allowance.")
                check_status(status, bench=bench)
                if releasing and (finished or status & selected_bit):
                    raise RuntimeError("Homing reached the selected end before switch release was verified.")
                if not releasing and status & opposite_bit:
                    raise RuntimeError("Opposite hardware limit became active during homing.")
                if status & selected_bit and not seen_selected:
                    seen_selected = True
                    backoff_deadline = sampled_at + 12
                    log(f"Home limit asserted at {position} counts.")
                if bench and not seen_selected and position > origin + 64:
                    raise RuntimeError("Encoder travelled away from the top during the home approach.")
                if bench and backoff_deadline is not None and sampled_at >= backoff_deadline:
                    raise TimeoutError("Home backoff did not finish within 12 seconds.")
                if finished and status & HOMED and not status & MOVING:
                    if status & selected_bit:
                        raise RuntimeError("The selected home limit is still active after homing.")
                    if bench and (not seen_selected or abs(position) > 16):
                        raise RuntimeError("Home did not verify a top-switch trip and a return to zero.")
                    if position == idle_home_position:
                        idle_confirmed = True
                        log(f"Homed {end} at {position} counts; "
                            f"selected switch seen in polling={seen_selected}.")
                        return position
                    idle_home_position = position
                else:
                    idle_home_position = None
                # Native home can reset the position counter at completion.
                if not finished:
                    step = abs(position - previous)
                    if bench:
                        allowance = int(10000 * (sampled_at - previous_sample)) + 256
                        if step > allowance:
                            if not seen_selected or rebased or abs(position) > allowance:
                                raise RuntimeError("Unexpected encoder jump during homing.")
                            log(f"Native home rebased the counter at {position} counts.")
                            rebased = True
                            step = allowance
                    travelled += step
                    if travelled > max_travel_counts:
                        raise RuntimeError("Homing exceeded the encoder travel allowance.")
                if releasing:
                    if time.monotonic() >= release_deadline:
                        raise TimeoutError("Opposite hardware limit release exceeded its time allowance.")
                    if travelled > release_travel_counts:
                        raise RuntimeError("Opposite hardware limit release exceeded its encoder travel allowance.")
                    if not status & opposite_bit:
                        releasing = False
                        log(f"Opposite hardware limit cleared after {travelled} counts.")
                previous = position
                previous_sample = sampled_at
                time.sleep(POLL_SECONDS)
            raise TimeoutError("Homing exceeded its time allowance.")
        except BaseException:
            try:
                stop_motion(read, write, log)
                idle_confirmed = True
            except (OSError, RuntimeError, KeyboardInterrupt) as exc:
                log(f"STOP could not be verified: {exc}. CUT POWER if the stage is moving.")
            raise
    finally:
        if changed and idle_confirmed:
            try:
                set_home(original)
            except (OSError, RuntimeError, KeyboardInterrupt):
                log(f"Could not verify restoration. Original raw settings: {original}.")
                raise
            log("Original homing settings restored and verified.")
        elif changed:
            log(f"Homing settings may still be changed. Original raw settings: {original}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    inspect = modes.add_parser("inspect", help="Read parameters and status without moving.")
    inspect.add_argument("--samples", type=int, default=1, choices=range(1, 241), metavar="1–240")
    home = modes.add_parser("home", help="Run native homing after bench checks and confirmation.")
    home.add_argument("end", choices=END)
    home.add_argument("--limits-checked", action="store_true", required=True,
                      help="Confirm both physical switches and their end mapping were checked.")
    home.add_argument("--timeout-s", type=int, required=True, choices=range(1, 301), metavar="1–300")
    home.add_argument("--max-travel-counts", type=int, required=True)
    home.add_argument("--release-timeout-s", type=float,
                      help="Time allowance to clear an already active opposite limit.")
    home.add_argument("--release-travel-counts", type=int,
                      help="Encoder travel allowance to clear an already active opposite limit.")
    args = parser.parse_args()
    if args.mode == "home" and args.max_travel_counts <= 0:
        parser.error("--max-travel-counts must be positive.")

    folder = Path(__file__).resolve().with_name("tdc001_debug_runs")
    folder.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"tdc001_{args.mode}_{stamp}.log"
    print(f"Diagnostic log: {path}", flush=True)
    with path.open("x", encoding="utf-8", buffering=1) as stream:
        def log(message):
            print(message, flush=True)
            print(f"{datetime.now(timezone.utc).isoformat(timespec='milliseconds')} {message}", file=stream)

        try:
            require_kinesis_closed()
            with apt.connect(USB_SERIAL) as (read, write):
                model, internal_serial, firmware = apt.read_identity(read, write, log)
                log(f"{model} USB serial {USB_SERIAL.decode()}, internal serial {internal_serial}, "
                    f"firmware raw {firmware}")
                if args.mode == "inspect":
                    inspect_stage(read, write, args.samples, log)
                    return 0

                def confirm():
                    phrase = f"HOME {args.end.upper()}"
                    if input(f"Stage secured and clear, hand at power switch? Type {phrase}: ") != phrase:
                        raise RuntimeError("Homing cancelled at confirmation.")

                home_stage(read, write, args.end, args.timeout_s, args.max_travel_counts, confirm, log,
                           release_timeout_s=args.release_timeout_s,
                           release_travel_counts=args.release_travel_counts)
                return 0
        except KeyboardInterrupt:
            log("Cancelled by operator.")
            return 130
        except (OSError, RuntimeError, ValueError, EOFError, subprocess.SubprocessError) as exc:
            log(f"ERROR {exc}")
            return 1


if __name__ == "__main__":
    sys.exit(main())
