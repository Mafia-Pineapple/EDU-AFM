"""A simulated bench controller for driver tests, built on the copied travel-test fake."""

from contextlib import contextmanager
import struct

from coarse_approach.mechanisms.tdc001 import tdc001_apt as apt
from coarse_approach.mechanisms.tdc001 import tdc001_home as homing
from tests.tdc001.test_tdc001_travel import TravelController


class BenchController(TravelController):
    def __init__(self, position, *, identity=homing.BENCH_IDENTITY, limits=(2, 0), backlash=246, **options):
        super().__init__(position, **options)
        self.limits = limits
        self.identity = identity
        self.backlash = backlash
        self.ignore_backlash_write = False
        self.stuck = False
        self.unplugged = False

    def read(self, size):
        if self.unplugged:
            raise OSError("FT_Read failed with FTDI error 4.")
        return super().read(size)

    def write(self, packet):
        if self.unplugged:
            raise OSError("FT_Write failed with FTDI error 4.")
        message, parameter, _, _ = apt.HEADER.unpack_from(packet)
        if message == 0x0005:
            model, serial, firmware = self.identity
            self.reply(0x0006, struct.pack("<I8sHI", serial, model.encode(), 16, firmware).ljust(84, b"\0"))
        elif message == 0x043A:
            if not self.ignore_backlash_write:
                self.backlash, = struct.unpack_from("<i", packet, 8)
        elif message == 0x043B:
            self.reply(0x043C, struct.pack("<Hi", 1, self.backlash))
        elif self.stuck and message == 0x0465:
            pass                                    # the stop request is ignored
        elif self.stuck and message == 0x0490:
            self.position += 10
            self.state = "moving"
            self.reply(0x0491, self.status_payload())
        else:
            super().write(packet)
            return
        self.packets.append((message, parameter))

    def sent(self, message):
        return [packet for packet in self.packets if packet[0] == message]

    def connect(self, serial, library=None):
        @contextmanager
        def session():
            self.opened = True
            try:
                yield self.read, self.write
            finally:
                self.closed = True
        return session()
