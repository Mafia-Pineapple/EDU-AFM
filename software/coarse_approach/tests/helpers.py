"""Shared test utilities."""

from coarse_approach.mechanisms.base import Run


class FakeClock:
    """A clock that only advances when something sleeps on it."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += max(seconds, 0.001)


def quiet_log(message, visible=True):
    pass


def free_run(readings=None):
    return Run(cancelled=lambda: False,
               on_reading=(readings.append if readings is not None else lambda reading: None))


def cancel_after(count):
    """A Run that reports cancelled once `count` readings have been delivered."""
    seen = []
    return Run(cancelled=lambda: len(seen) >= count, on_reading=seen.append)
