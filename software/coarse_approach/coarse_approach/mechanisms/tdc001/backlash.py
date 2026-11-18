"""Read the TDC001's backlash compensation, and zero it for the length of a trial run.

APT general move parameters: SET 0x043A, REQ 0x043B, GET 0x043C; payload is the
channel (word) and the backlash distance in encoder counts (long).

Tested against simulated replies only. Confirm on the bench that the session log
shows the value as found before the run and the same value restored after it.

If the app is killed or loses the controller while compensation is zeroed, the
controller keeps zero. Every failure to restore says so in the fault text.
"""

from contextlib import contextmanager
import struct

from ..base import StopUnverified
from . import tdc001_apt as apt
from .tdc001_home import MOVING, check_status, send_packet
from .tdc001_move import MAX_BACKLASH


BACKLASH = 0x043B, 0x043C, 1, 6
SET_BACKLASH = 0x043A
FIELDS = struct.Struct("<Hi")
NOT_RESTORED = "Original backlash compensation could not be restored."


def read_backlash(read, write, log):
    channel, counts = FIELDS.unpack(apt.query(read, write, BACKLASH, log))
    if channel != 1:
        raise RuntimeError(f"Expected backlash settings for channel 1, received {channel}.")
    return counts


def _require_stationary(read, write, log):
    _, status = apt.read_status(read, write, log)
    check_status(status, bench=True)
    if status & MOVING:
        raise RuntimeError("The stage must be stationary before changing backlash compensation.")


def _write(read, write, log, counts, failure):
    send_packet(write, log, SET_BACKLASH, payload=FIELDS.pack(1, counts))
    if read_backlash(read, write, log) != counts:
        raise RuntimeError(failure)


@contextmanager
def zero_backlash(read, write, log):
    """Run the body with backlash compensation at zero, then put the original back."""
    original = read_backlash(read, write, log)
    log(f"Backlash compensation as found: {original} counts.")
    if not 0 <= original <= MAX_BACKLASH:
        raise RuntimeError(f"Backlash compensation exceeds the bench allowance: {original} counts.")
    if original == 0:
        yield
        return
    _require_stationary(read, write, log)       # nothing has been changed if this refuses
    risk = f"Backlash compensation may be left at 0 (was {original} counts)."

    def restore():
        _require_stationary(read, write, log)
        _write(read, write, log, original, NOT_RESTORED)
        log(f"Backlash compensation restored to {original} counts.")

    def not_restored(exc):
        log(f"Backlash compensation was NOT restored to {original} counts: {exc}")

    try:
        # From the first write onward, every way out attempts the restore.
        _write(read, write, log, 0, "Backlash setting did not match the controller readback.")
        log(f"Backlash compensation {original} counts set to 0 for this run.")
        yield
    except BaseException as cause:
        try:
            restore()
        except (OSError, RuntimeError) as exc:
            not_restored(exc)
            if isinstance(cause, StopUnverified):
                # The stage may still be moving: keep that warning first.
                raise StopUnverified(f"{cause} {risk}") from exc
            raise RuntimeError(f"{NOT_RESTORED} {risk} First failure: {cause}") from exc
        raise
    else:
        try:
            restore()
        except (OSError, RuntimeError) as exc:
            not_restored(exc)
            raise RuntimeError(f"{NOT_RESTORED} {risk} {exc}") from exc
