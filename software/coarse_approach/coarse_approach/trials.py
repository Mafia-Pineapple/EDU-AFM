"""Repeatability trials for any mechanism. No Qt imports.

Two trial types, from steps 4 and 5 of the bench test protocol:

  repeat_same_direction  back off, then approach the target from the same side every time
  reversal               approach the same target alternately from each side

Each run writes one CSV. The first ten columns are those of positioning_trials_template.csv.
measured_position_um and reference_uncertainty_k2_um are left blank on purpose: these rows
hold the controller's own encoder readings, which are not independent evidence of position.
Fill those two columns from an independent instrument before analysing the file.
"""

from contextlib import nullcontext
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import math
from pathlib import Path
import re
import statistics
import time
from typing import Optional

from .mechanisms.base import End, Reference, Result, Stopped


SAME_DIRECTION = "repeat_same_direction"
REVERSAL = "reversal"
KINDS = (SAME_DIRECTION, REVERSAL)
COLUMNS = (
    "trial_id", "mechanism_id", "test_condition", "direction", "commanded_position_um",
    "measured_position_um", "reference_uncertainty_k2_um", "payload_mass_kg", "valid", "notes",
    "native_unit", "commanded_native", "settled_native", "dwell_end_native", "settle_error_native",
    "raw_status", "command_utc", "settled_utc", "dwell_end_utc", "speed_percent",
    "compensation_native", "reference",
)
NOTE_PREFIX = "nominal scale; encoder only; "
SLICE_S = 0.1
SETTLE_READINGS = 3
SETTLE_LIMIT_S = 10
MIN_BACKOFF_MM = 0.05       # well above any controller's arrival tolerance, so the back-off is a real move
MAX_REPEATS = 500
MAX_DWELL_S = 600


@dataclass(frozen=True)
class TrialPlan:
    kind: str
    target_mm: float
    backoff_mm: float
    approach_from: End
    repeats: int = 30
    dwell_s: float = 2.0
    mechanism_id: str = ""
    payload_kg: Optional[float] = None
    notes: str = ""
    zero_compensation: bool = False


@dataclass(frozen=True)
class Summary:
    """Settle error (settled minus commanded, native units) over the valid rows."""
    n: int
    mean: Optional[float]
    sd: Optional[float]
    span: Optional[float]


def parse_number(text):
    """Read a number typed by the operator. Decimal commas are refused, not guessed at."""
    text = str(text).strip()
    if not text:
        raise ValueError("Enter a number.")
    if "," in text:
        raise ValueError("Use a decimal point, not a comma.")
    try:
        value = float(text)
    except ValueError:
        raise ValueError(f"'{text}' is not a number.") from None
    if not math.isfinite(value):
        raise ValueError(f"'{text}' is not a usable number.")
    return value


def sides(plan):
    """The side each trial approaches from, in order."""
    other = End.HIGH if plan.approach_from is End.LOW else End.LOW
    if plan.kind == REVERSAL:
        return [plan.approach_from if index % 2 == 0 else other for index in range(plan.repeats)]
    return [plan.approach_from] * plan.repeats


def backoff_point(plan, side):
    return plan.target_mm - plan.backoff_mm if side is End.LOW else plan.target_mm + plan.backoff_mm


def mechanism_id(plan, mechanism):
    return "SIMULATED" if mechanism.description.simulated else plan.mechanism_id.strip()


def validate(plan, mechanism, reading, *, has_compensation=None):
    """Raise ValueError with a message for the operator if the plan cannot be run.

    Pass has_compensation when calling from outside the session thread, so that the
    mechanism is not queried from two threads at once.
    """
    description = mechanism.description
    travel = description.travel_mm
    if reading.reference is not Reference.BOTH_ENDS:
        raise ValueError("Home both ends before running trials.")
    if plan.kind not in KINDS:
        raise ValueError("Choose a trial type.")
    if type(plan.repeats) is not int or not 1 <= plan.repeats <= MAX_REPEATS:
        raise ValueError(f"Repeats must be a whole number from 1 to {MAX_REPEATS}.")
    for name, value in (("Target", plan.target_mm), ("Back-off", plan.backoff_mm), ("Dwell", plan.dwell_s)):
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be a number.")
    if not 0 <= plan.dwell_s <= MAX_DWELL_S:
        raise ValueError(f"Dwell must be from 0 to {MAX_DWELL_S} seconds.")
    if not 0 < plan.target_mm < travel:
        raise ValueError(f"Target must be inside the travel, between 0 and {travel:g} mm. "
                         "A target on a limit switch would end the run at the switch.")
    if plan.backoff_mm < MIN_BACKOFF_MM:
        raise ValueError(f"Back-off distance must be at least {MIN_BACKOFF_MM:g} mm.")
    for side in set(sides(plan)):
        point = backoff_point(plan, side)
        if not 0 < point < travel:
            raise ValueError(f"The back-off point toward the {description.end_name(side)} would be "
                             f"{point:g} mm, not inside the 0 to {travel:g} mm travel. "
                             "Reduce the back-off or move the target.")
    if plan.payload_kg is not None and (not math.isfinite(plan.payload_kg) or plan.payload_kg < 0):
        raise ValueError("Payload mass must be zero or more.")
    if not description.simulated and not plan.mechanism_id.strip():
        raise ValueError("Enter a mechanism ID so the file says what was tested.")
    if has_compensation is None and plan.zero_compensation:
        has_compensation = mechanism.compensation() is not None
    if plan.zero_compensation and not has_compensation:
        raise ValueError("This mechanism has no controller compensation to set to zero.")


def csv_path(folder, plan, mechanism, now):
    name = re.sub(r"[^A-Za-z0-9-]+", "_", mechanism_id(plan, mechanism)).strip("_") or "unnamed"
    return folder / f"trials_{name}_{plan.kind}_{now.strftime('%Y%m%dT%H%M%SZ')}.csv"


def summarize(rows):
    errors = []
    for row in rows:
        if str(row.get("valid")) == "1":
            try:
                errors.append(int(row["settle_error_native"]))
            except (KeyError, ValueError):
                continue
    if not errors:
        return Summary(0, None, None, None)
    return Summary(len(errors), statistics.fmean(errors),
                   statistics.stdev(errors) if len(errors) > 1 else None, max(errors) - min(errors))


def _utc(now):
    return now().isoformat(timespec="milliseconds")


def run_trials(mechanism, plan, run, path, on_row, *, sleep=time.sleep,
               now=lambda: datetime.now(timezone.utc), on_phase=None):
    """Run the plan, writing each row to `path` as it completes. Returns a Result.

    Stop, a failed move or a lost connection writes the interrupted trial with valid 0
    and re-raises. A limit contact or a stage that will not settle ends the run early
    and is reported in the Result. Rows already written are always kept.
    """
    description = mechanism.description
    identity = mechanism_id(plan, mechanism)

    def phase(trial, name):
        if on_phase is not None:
            on_phase(trial, name)

    def check(trial):
        if run.cancelled():
            reading = mechanism.poll()
            if reading.moving:
                reading = mechanism.stop()      # raises StopUnverified if the stop is not confirmed
            raise Stopped(reading)

    def observe():
        reading = mechanism.poll()
        run.on_reading(reading)
        return reading

    def settle(trial):
        """Wait for consecutive identical idle readings. None means it never settled."""
        matching, previous, waited = 0, None, 0.0
        while waited <= SETTLE_LIMIT_S:
            check(trial)
            reading = observe()
            matching = matching + 1 if not reading.moving and reading.native == previous else int(not reading.moving)
            previous = reading.native
            if matching >= SETTLE_READINGS:
                return reading
            sleep(SLICE_S)
            waited += SLICE_S
        return None

    def dwell(trial):
        remaining = plan.dwell_s
        while remaining > 0:
            check(trial)
            step = min(SLICE_S, remaining)
            sleep(step)
            remaining -= step
        check(trial)

    try:
        stream = path.open("x", newline="", encoding="utf-8")
    except OSError as exc:
        # Nothing has moved. This is a rejected request, not a lost connection.
        raise ValueError(f"Could not create the trial file {path}: {exc}") from exc
    with stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        stream.flush()

        def write(row, valid, reason=""):
            row["valid"] = "1" if valid else "0"
            row["notes"] = NOTE_PREFIX + "; ".join(part for part in (reason, plan.notes.strip()) if part)
            writer.writerow(row)
            stream.flush()
            on_row(dict(row))

        recorded = 0
        with (mechanism.zeroed_compensation(run) if plan.zero_compensation else nullcontext()):
            compensation = mechanism.compensation()
            commanded = mechanism.mm_to_native(plan.target_mm)
            for trial, side in enumerate(sides(plan), start=1):
                row = dict.fromkeys(COLUMNS, "")
                row.update(
                    trial_id=trial, mechanism_id=identity, test_condition=plan.kind,
                    direction=1 if side is End.LOW else -1,
                    commanded_position_um=f"{plan.target_mm * 1000:.3f}",
                    payload_mass_kg="" if plan.payload_kg is None else f"{plan.payload_kg:g}",
                    native_unit=description.native_unit, commanded_native=commanded,
                    speed_percent=mechanism.speed_percent,
                    compensation_native="" if compensation is None else compensation,
                )
                try:
                    check(trial)
                    phase(trial, "backoff")
                    result = mechanism.move_to_mm(backoff_point(plan, side), run)
                    if not result.detail.endswith("switch contact"):
                        check(trial)
                        phase(trial, "approach")
                        row["command_utc"] = _utc(now)
                        result = mechanism.move_to_mm(plan.target_mm, run)
                    if result.detail.endswith("switch contact"):
                        row["raw_status"] = result.reading.raw
                        write(row, False, result.detail)
                        return Result(result.reading, f"ended at limit after {recorded} trials")
                    phase(trial, "settle")
                    settled = settle(trial)
                    if settled is None:
                        write(row, False, "did not settle")
                        return Result(mechanism.poll(), f"trial {trial} did not settle; {recorded} trials recorded")
                    row.update(settled_native=settled.native, settle_error_native=settled.native - commanded,
                               raw_status=settled.raw, settled_utc=_utc(now), reference=settled.reference.value)
                    phase(trial, "dwell")
                    dwell(trial)
                    end = observe()
                    row.update(dwell_end_native=end.native, dwell_end_utc=_utc(now))
                    changed = ("moving" if end.moving else "fault" if end.fault else
                               "limit active" if end.low_limit or end.high_limit else "")
                except Stopped:
                    write(row, False, "stopped by operator")
                    raise
                except (OSError, RuntimeError, ValueError) as exc:
                    write(row, False, f"failed: {exc}")
                    raise
                if changed:
                    write(row, False, f"{changed} during dwell")
                    continue
                write(row, True)
                recorded += 1
            return Result(mechanism.poll(), f"{recorded} trials recorded")


RUN_NAME = re.compile(r"^trials_(?P<mechanism>.+)_(?P<kind>%s)_(?P<stamp>\d{8}T\d{6}Z)$" % "|".join(KINDS))


@dataclass(frozen=True)
class SavedRun:
    """One trial file already on disk."""
    path: Path
    mechanism: str
    kind: str
    when: datetime          # when the run started, UTC
    trials: int             # rows written
    valid: int              # rows marked valid


def saved_runs(folder, limit=8):
    """The most recent trial files in `folder`, newest first. Anything that is not a trial file is skipped."""
    found = []
    try:
        candidates = list(Path(folder).glob("trials_*.csv"))
    except OSError:
        return []
    for path in candidates:
        match = RUN_NAME.match(path.stem)
        if not match:
            continue
        when = datetime.strptime(match["stamp"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        found.append((when, path, match["mechanism"], match["kind"]))
    found.sort(key=lambda item: item[0], reverse=True)
    runs = []
    for when, path, mechanism, kind in found[:limit]:
        try:
            with path.open(newline="", encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
        except (OSError, ValueError, csv.Error):
            continue
        runs.append(SavedRun(path, mechanism, kind, when, len(rows),
                             sum(1 for row in rows if str(row.get("valid")) == "1")))
    return runs
