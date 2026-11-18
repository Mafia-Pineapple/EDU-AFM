"""A simulated stage, for running and demonstrating the app with no hardware."""

import math
import random
import time

from .base import Connection, Description, End, Mechanism, Reading, Reference, Result, Stopped


TOP = 20_000            # counter value at the top switch; unknown to the app until it is found
SPAN = 1_000_000
BOTTOM = TOP + SPAN
START = 400_000
FULL_SPEED = 200_000    # counts per second at 100%
TICK = 0.05
SETTLE_ERROR = 3


class Simulated(Mechanism):
    description = Description(
        key="simulated", name="Simulated stage", native_unit="counts", travel_mm=50.0,
        low_name="top", high_name="bottom", can_home=True, can_set_speed=True, simulated=True,
    )

    def __init__(self, settings, log, *, clock=time.monotonic, sleep=time.sleep, seed=None):
        super().__init__(settings, log)
        self._clock = clock
        self._sleep = sleep
        self._random = random.Random(seed)
        self._position = float(START)
        self._connected = False
        self._moving = False
        self._origin = None
        self._span = SPAN
        self._both = False

    # Scale --------------------------------------------------------------------

    def mm_to_native(self, mm):
        return (self._origin or 0) + round(mm * self._span / self.description.travel_mm)

    def native_to_mm(self, native):
        return (native - (self._origin or 0)) * self.description.travel_mm / self._span

    # Session ------------------------------------------------------------------

    def connect(self):
        self._connected = True
        self._origin = None
        self._both = False
        self.log("Simulated stage connected. No hardware is being driven.")
        return Connection("Simulated stage connected", True, "")

    def disconnect(self):
        self._connected = False

    def poll(self):
        if not self._connected:
            raise RuntimeError("The simulated stage is not connected.")
        return self._reading()

    def stop(self):
        self._moving = False
        return self._reading()

    def _reading(self):
        native = round(self._position)
        low, high = native <= TOP, native >= BOTTOM
        if self._both:
            reference = Reference.BOTH_ENDS
        elif self._origin is not None:
            reference = Reference.ONE_END
        else:
            reference = Reference.NONE
        return Reading(
            native=native, mm=self.native_to_mm(native), reference=reference, moving=self._moving,
            enabled=True, low_limit=low, high_limit=high, fault=None,
            raw=f"0x{low | high << 1:02X}", note="Moving" if self._moving else "Idle",
        )

    # Commands -----------------------------------------------------------------

    def jog(self, native_delta, run):
        self.poll()
        target = round(self._position) + native_delta
        if self._both:
            clamped = max(self._origin, min(self._origin + self._span, target))
            if clamped != target:
                self.log("Jog shortened to the homed travel boundary.")
            target = clamped
        return self._travel(target, run)

    def move_to_mm(self, mm, run):
        self.poll()
        if not self._both:
            raise ValueError("Home both ends in this connection before using a millimetre target.")
        if not math.isfinite(mm) or not 0 <= mm <= self.description.travel_mm:
            raise ValueError(f"Enter a target between 0 and {self.description.travel_mm:g} mm.")
        return self._travel(self.mm_to_native(mm), run)

    def seek_end(self, end, run):
        reading = self.poll()
        if reading.low_limit if end is End.LOW else reading.high_limit:
            return self._contact(run)
        return self._travel(TOP - SPAN if end is End.LOW else BOTTOM + SPAN, run)

    def home(self, run):
        self.poll()
        self._both = False
        nearest_low = self._position - TOP <= BOTTOM - self._position
        order = (End.LOW, End.HIGH) if nearest_low else (End.HIGH, End.LOW)
        found = {}
        for end in order:
            found[end] = self.seek_end(end, run).reading.native
        self._origin = found[End.LOW]
        self._span = found[End.HIGH] - found[End.LOW]
        self._both = True
        self.log(f"Home complete: top {self._origin}, bottom {found[End.HIGH]}, span {self._span} counts.")
        return Result(self._reading(), "both ends referenced")

    def _travel(self, target, run):
        direction = 1 if target > self._position else -1
        start = self._reading()
        if (direction < 0 and start.low_limit) or (direction > 0 and start.high_limit):
            raise RuntimeError("That move points toward the active limit. Choose the opposite sign.")
        self._moving = True
        last = self._clock()
        try:
            while True:
                if run.cancelled():
                    self._moving = False
                    raise Stopped(self._reading())
                self._sleep(TICK)
                now = self._clock()
                step = FULL_SPEED * self.speed_percent / 100 * (now - last)
                last = now
                arrived = step >= abs(target - self._position)
                self._position = float(target) if arrived else self._position + direction * step
                if not TOP < self._position < BOTTOM:
                    self._position = float(max(TOP, min(BOTTOM, self._position)))
                    self._moving = False
                    return self._contact(run)
                if arrived:
                    settled = target + self._random.randint(-SETTLE_ERROR, SETTLE_ERROR)
                    self._position = float(max(TOP + 1, min(BOTTOM - 1, settled)))
                    self._moving = False
                    reading = self._reading()
                    run.on_reading(reading)
                    return Result(reading, "coordinate reached")
                run.on_reading(self._reading())
        finally:
            self._moving = False

    def _contact(self, run):
        native = round(self._position)
        end = End.LOW if native <= TOP else End.HIGH
        if not self._both:
            self._origin = native if end is End.LOW else native - self._span
        reading = self._reading()
        run.on_reading(reading)
        return Result(reading, f"{self.description.end_name(end)} switch contact")
