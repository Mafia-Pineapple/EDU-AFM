"""The Thorlabs TDC001 controller with the MTS50 stage, as measured on the bench.

This wraps the bench modules (tdc001_apt, tdc001_home, tdc001_move, tdc001_travel)
without changing them, and reproduces the behaviour of the earlier tdc001_app.py.
The low end is the stage's top (0 mm); the high end is the bottom.
"""

from contextlib import ExitStack, contextmanager
import math

from ..base import Connection, Description, End, Mechanism, Reading, Reference, Result, Stopped, StopUnverified
from . import tdc001_apt as apt
from . import tdc001_home as homing
from . import tdc001_move as motion
from . import tdc001_travel as travel
from .backlash import read_backlash, zero_backlash
from .read_tdc001 import USB_SERIAL, require_kinesis_closed


BENCH_SERIAL = b"83812081"
UNVERIFIED = "STOP could not be verified"
FLAG = {End.LOW: homing.TOP_LIMIT, End.HIGH: homing.BOTTOM_LIMIT}


class Tdc001(Mechanism):
    description = Description(
        key="tdc001", name="TDC001 / MTS50", native_unit="counts", travel_mm=float(travel.NOMINAL_MM),
        low_name="top", high_name="bottom", can_home=True, can_set_speed=True, simulated=False,
    )
    DEFAULT_SETTINGS = {"jog_counts": [500, 2500, 10_000, 50_000], "span_counts": travel.NOMINAL_SPAN,
                        "travel_speed_percent": 100}
    JOG_RANGE = (motion.MIN_COUNTS, motion.MAX_COUNTS)

    def __init__(self, settings, log, *, connect=apt.connect, kinesis_check=require_kinesis_closed):
        super().__init__(settings, log)
        self._connect = connect
        self._kinesis_check = kinesis_check
        self._span = self._settings["span_counts"]
        self._origin = None
        self._estimate = 0
        self._calibrated = False
        self._permitted = False
        self._stack = None
        self._io = None
        self._unverified = None

    # Settings and scale -------------------------------------------------------

    @classmethod
    def clean_settings(cls, saved):
        cleaned = super().clean_settings(saved)
        span = saved.get("span_counts") if isinstance(saved, dict) else None
        if type(span) is int and travel.MIN_SPAN <= span <= travel.MAX_SPAN:
            cleaned["span_counts"] = span
        return cleaned

    def settings(self):
        return {**super().settings(), "span_counts": self._span}

    def mm_to_native(self, mm):
        return self._estimate + round(mm * self._span / travel.NOMINAL_MM)

    def native_to_mm(self, native):
        return (native - self._estimate) * travel.NOMINAL_MM / self._span

    # Logging ------------------------------------------------------------------

    def _wire(self, message):
        """Log for commands: protocol bytes go to the file only."""
        if message.startswith(UNVERIFIED):
            self._unverified = message
        self.log(message, not message.startswith("APT "))

    def _quiet(self, message):
        self.log(message, False)

    # Session ------------------------------------------------------------------

    def connect(self):
        self._kinesis_check()
        stack = ExitStack()
        try:
            read, write = stack.enter_context(self._connect(USB_SERIAL))
            identity = apt.read_identity(read, write, self._wire)
            model, serial, firmware = identity
            self.log(f"Internal serial {serial}, firmware raw {firmware}")
            _, limits = homing.parameters(read, write, self._wire)
            permitted = USB_SERIAL == BENCH_SERIAL and identity == homing.BENCH_IDENTITY
            reason = "" if permitted else "Connected identity differs from the measured bench setup."
            try:
                homing.check_limit_modes(limits, bench=True)
            except RuntimeError as exc:
                permitted, reason = False, str(exc)
            if permitted:
                self.log("Bench switch mapping verified in manual tests. Raw CCW mode retained.")
                self.log("Legacy status bit 0x00004000 is recorded as telemetry on this unit.")
        except BaseException:
            stack.close()
            raise
        self._stack, self._io, self._permitted = stack, (read, write), permitted
        self._origin, self._calibrated, self._estimate = None, False, 0
        return Connection(f"{model} connected · USB {USB_SERIAL.decode()}", permitted, reason)

    def disconnect(self):
        stack, self._stack, self._io = self._stack, None, None
        self._permitted = False
        self._origin, self._calibrated = None, False
        if stack is not None:
            stack.close()

    def _port(self):
        if self._io is None:
            raise RuntimeError("The TDC001 is not connected.")
        return self._io

    def poll(self):
        read, write = self._port()
        position, status = apt.read_status(
            read, write, self._quiet,
            on_motion_event=lambda message: self.log(apt.MOTION_EVENTS[message]),
        )
        return self._reading(position, status)

    def _reading(self, position, status):
        flags = status & homing.HARD_LIMITS
        if flags in travel.END_NAME and self._origin is None:
            self._origin = position if flags == homing.TOP_LIMIT else position - self._span
        moving = bool(status & homing.MOVING)
        note = "Moving" if moving else "Idle"
        if self._calibrated:
            reference, origin = Reference.BOTH_ENDS, self._origin
        elif self._origin is not None:
            reference, origin = Reference.ONE_END, self._origin
        elif status & homing.HOMED:
            reference, origin = Reference.NONE, -homing.BENCH_HOME[4]
            note += " · estimated from previous native Home"
        else:
            reference, origin = Reference.NONE, 0
            note += " · estimated from counter zero"
        self._estimate = origin
        fault = "Controller fault" if status & homing.BENCH_FAULTS else None
        if not self._permitted:
            note += " · Motion locked by identity or limit configuration"
        elif fault:
            note += " · Controller fault"
        elif not status & homing.ENABLED:
            note += " · Channel disabled"
        elif flags == homing.HARD_LIMITS:
            note += " · Both limits active"
        elif moving:
            note += " · New commands locked during motion"
        return Reading(
            native=position, mm=(position - origin) * travel.NOMINAL_MM / self._span, reference=reference,
            moving=moving, enabled=bool(status & homing.ENABLED),
            low_limit=bool(flags & homing.TOP_LIMIT), high_limit=bool(flags & homing.BOTTOM_LIMIT),
            fault=fault, raw=f"0x{status:08X}", note=note,
        )

    def stop(self):
        read, write = self._port()
        try:
            return self._reading(*homing.stop_motion(read, write, self._wire))
        except (OSError, RuntimeError) as exc:
            raise StopUnverified(f"{UNVERIFIED}: {exc}. CUT POWER if the stage is moving.") from exc

    # Commands -----------------------------------------------------------------

    def _command(self, run, request, *, home=False):
        """Set the travel speed, run one request from the bench modules, and name the outcome."""
        read, write = self._port()
        if not self._permitted:
            raise RuntimeError("Motion locked. The connected controller is not the measured bench setup.")
        contact = []

        def report(position, status):
            run.on_reading(self._reading(position, status))

        def reached(end, position):
            self.log(f"{travel.END_NAME[end].title()} limit reached at {position} counts.")
            contact.append(end)
            if not self._calibrated:
                self._origin = position if end == homing.TOP_LIMIT else position - self._span

        callbacks = dict(cancel_requested=run.cancelled, on_status=report, on_limit=reached)
        self._unverified = None
        try:
            if run.cancelled():
                raise KeyboardInterrupt
            motion.set_travel_speed(read, write, self.speed_percent, self._wire)
            if run.cancelled():
                raise KeyboardInterrupt
            value = request(read, write, callbacks)
        except motion.VerifiedStop as exc:
            raise Stopped(self._reading(*exc.reading)) from None
        except KeyboardInterrupt:
            # Cancelled before a movement was requested.
            raise Stopped(self.poll()) from None
        except (RuntimeError, OSError) as exc:
            # A failed stop is reported in the log by the bench modules. Whatever error finally
            # surfaces (a later restore step may replace it), that warning must reach the operator.
            if self._unverified:
                raise StopUnverified(self._unverified) from exc
            raise
        if home:
            self._origin, bottom = value
            self._span = bottom - self._origin
            self._calibrated = True
            detail = "both ends referenced"
        elif contact:
            detail = f"{travel.END_NAME[contact[-1]]} switch contact"
        else:
            detail = "coordinate reached"
        return Result(self.poll(), detail)

    def jog(self, native_delta, run):
        top, span, calibrated = self._origin, self._span, self._calibrated

        def request(read, write, callbacks):
            if calibrated:
                return travel.jog_within_travel(read, write, native_delta, top, span, self._wire, **callbacks)
            return motion.move_stage(read, write, native_delta, self._wire, bench=True,
                                     operation_deadline=travel.travel_deadline(read, write, self._wire),
                                     **callbacks)

        return self._command(run, request)

    def seek_end(self, end, run):
        top, span, calibrated = self._origin, self._span, self._calibrated
        flag = FLAG[end]

        def request(read, write, callbacks):
            if calibrated:
                goal = 0 if flag == homing.TOP_LIMIT else travel.NOMINAL_MM
                return travel.move_to_mm(read, write, goal, top, span, self._wire, **callbacks)
            return travel.seek_end(read, write, flag, self._wire, top=top, span=span, **callbacks)

        return self._command(run, request)

    def home(self, run):
        top, span = self._origin, self._span
        self._port()
        if self._permitted:
            self._calibrated, self._origin = False, None

        def request(read, write, callbacks):
            return travel.home_both(read, write, top, span, self._wire, **callbacks)

        return self._command(run, request, home=True)

    def move_to_mm(self, mm, run):
        if not self._calibrated:
            raise ValueError("Home both ends in this connection before using a millimetre target.")
        if not math.isfinite(mm) or not 0 <= mm <= travel.NOMINAL_MM:
            raise ValueError(f"Enter a target between 0 and {travel.NOMINAL_MM} mm.")
        top, span = self._origin, self._span

        def request(read, write, callbacks):
            return travel.move_to_mm(read, write, mm, top, span, self._wire, **callbacks)

        return self._command(run, request)

    # Controller-side backlash compensation ------------------------------------

    def compensation(self):
        read, write = self._port()
        return read_backlash(read, write, self._quiet)

    @contextmanager
    def zeroed_compensation(self, run):
        read, write = self._port()
        if not self._permitted:
            raise RuntimeError("Motion locked. The connected controller is not the measured bench setup.")
        with zero_backlash(read, write, self._wire):
            yield
