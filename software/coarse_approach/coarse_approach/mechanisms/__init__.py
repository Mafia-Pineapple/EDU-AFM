"""Mechanism drivers. Add a driver by importing its class here and registering its key."""

from .simulated import Simulated
from .tdc001.driver import Tdc001

REGISTRY = {cls.description.key: cls for cls in (Tdc001, Simulated)}
