"""Simulated instrument data, for learning the app and for testing it without hardware.

Nothing in this package talks to hardware or to Qt. Each simulator is a plain object the interface can
step, so the simulators for the other subsystems can be added beside this one and driven the same way.
"""

from .scan import SimulatedSample, SimulatedScan

__all__ = ["SimulatedSample", "SimulatedScan"]
