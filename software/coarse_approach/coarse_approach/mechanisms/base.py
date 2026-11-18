"""The interface every coarse-approach mechanism driver implements.

A mechanism has two ends. LOW is the 0 mm end and HIGH is the far end; each driver
names them for the operator (the TDC001 bench stage calls them "top" and "bottom").
Positions are reported in the mechanism's native unit and in nominal millimetres.
"""

from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
import copy
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional


class End(Enum):
    LOW = "low"
    HIGH = "high"


class Reference(Enum):
    NONE = "Unreferenced"
    ONE_END = "Estimated from one switch"
    BOTH_ENDS = "Referenced to both switches"


@dataclass(frozen=True)
class Description:
    key: str
    name: str
    native_unit: str
    travel_mm: float
    low_name: str
    high_name: str
    can_home: bool
    can_set_speed: bool
    simulated: bool

    def end_name(self, end):
        return self.low_name if end is End.LOW else self.high_name


@dataclass(frozen=True)
class Reading:
    native: int
    mm: float
    reference: Reference
    moving: bool
    enabled: bool
    low_limit: bool
    high_limit: bool
    fault: Optional[str]
    raw: str
    note: str


@dataclass(frozen=True)
class Connection:
    identity: str
    motion_permitted: bool
    reason: str


@dataclass(frozen=True)
class Result:
    reading: Reading
    detail: str


@dataclass(frozen=True)
class Run:
    """What a command is given while it runs."""
    cancelled: Callable[[], bool]
    on_reading: Callable[[Reading], None]


class Stopped(Exception):
    """A command was cancelled and the mechanism confirmed it stopped."""

    def __init__(self, reading):
        super().__init__("Stopped by operator.")
        self.reading = reading


class StopUnverified(RuntimeError):
    """A stop was requested and the mechanism did not confirm it."""


# log(message, visible=True). Hidden messages go to the session file only.
Log = Callable[..., None]

SPEED_CHOICES = range(10, 101, 10)


class Mechanism(ABC):
    description: Description
    DEFAULT_SETTINGS = {"jog_counts": [500, 2500, 10_000, 50_000], "travel_speed_percent": 100}
    JOG_RANGE = (100, 50_000)

    def __init__(self, settings, log):
        self._settings = self.clean_settings(settings)
        self.log = log
        self.speed_percent = self._settings["travel_speed_percent"]

    # Settings -----------------------------------------------------------------

    @classmethod
    def valid_steps(cls, steps):
        low, high = cls.JOG_RANGE
        return (isinstance(steps, (list, tuple)) and len(steps) == 4
                and all(type(step) is int and low <= step <= high for step in steps)
                and list(steps) == sorted(set(steps)))

    @classmethod
    def clean_settings(cls, saved):
        """Keep each valid saved value; anything else falls back to its default."""
        cleaned = copy.deepcopy(cls.DEFAULT_SETTINGS)
        if not isinstance(saved, dict):
            return cleaned
        if cls.valid_steps(saved.get("jog_counts")):
            cleaned["jog_counts"] = list(saved["jog_counts"])
        speed = saved.get("travel_speed_percent")
        if type(speed) is int and speed in SPEED_CHOICES:
            cleaned["travel_speed_percent"] = speed
        return cleaned

    def settings(self):
        return {**self._settings, "travel_speed_percent": self.speed_percent}

    def jog_steps(self):
        return tuple(self._settings["jog_counts"])

    def set_jog_steps(self, steps):
        if not self.valid_steps(steps):
            low, high = self.JOG_RANGE
            raise ValueError(f"Enter four increasing whole {self.description.native_unit} "
                             f"from {low:,} to {high:,}.")
        self._settings["jog_counts"] = list(steps)

    # Scale --------------------------------------------------------------------

    @abstractmethod
    def mm_to_native(self, mm): ...

    @abstractmethod
    def native_to_mm(self, native): ...

    # Session ------------------------------------------------------------------

    @abstractmethod
    def connect(self) -> Connection: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    @abstractmethod
    def poll(self) -> Reading: ...

    # Commands. Each blocks, checks run.cancelled() at every wait, and on cancel
    # stops the mechanism and raises Stopped (confirmed) or StopUnverified.

    @abstractmethod
    def jog(self, native_delta, run) -> Result: ...

    @abstractmethod
    def move_to_mm(self, mm, run) -> Result: ...

    @abstractmethod
    def seek_end(self, end, run) -> Result: ...

    @abstractmethod
    def home(self, run) -> Result: ...

    @abstractmethod
    def stop(self) -> Reading: ...

    # Optional abilities -------------------------------------------------------

    def extra_actions(self):
        """Extra (label, command) pairs the Control page shows as buttons."""
        return []

    def compensation(self):
        """Controller-side backlash compensation in native units, or None if there is none."""
        return None

    def zeroed_compensation(self, run) -> AbstractContextManager:
        raise NotImplementedError("This mechanism has no controller-side compensation.")
