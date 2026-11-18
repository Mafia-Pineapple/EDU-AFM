"""Read-only TDC001 APT requests over the FTDI D2XX USB library."""

from contextlib import contextmanager
import ctypes as c
import os
from pathlib import Path
import struct
import sys
import time

from .read_tdc001 import REPLY_TIMEOUT_MS


HEADER = struct.Struct("<HHBB")
HOST = 0x01
CONTROLLER = 0x50
HARDWARE_INFO = 0x0005, 0x0006, 0, 84
DC_STATUS = 0x0490, 0x0491, 1, 14
MOTION_EVENTS = {0x0444: "Home completed", 0x0464: "Move completed", 0x0466: "Move stopped"}


def query(read, write, request, log, *, on_motion_event=None):
    request_id, reply_id, channel, size = request
    packet = HEADER.pack(request_id, channel, CONTROLLER, HOST)
    log(f"APT TX {packet.hex(' ')}")
    write(packet)
    deadline = time.monotonic() + REPLY_TIMEOUT_MS / 1000

    def read_exact(length):
        data = bytearray()
        while len(data) < length:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"No complete APT reply to 0x{request_id:04X} "
                                   f"({len(data)}/{length} bytes in current field).")
            data.extend(read(length - len(data)))
        return bytes(data)

    while True:
        header = read_exact(HEADER.size)
        received_id, length, destination, source = HEADER.unpack(header)
        log(f"APT RX header {header.hex(' ')}")
        # Bench firmware 1.0.7 returned zero address fields apart from the payload flag.
        route = (destination & 0x7F, source)
        if route in {(HOST, CONTROLLER), (0, 0)}:
            if received_id == reply_id and length == size and destination & 0x80:
                return read_exact(size)
            home_event = (received_id, length, bool(destination & 0x80)) == (0x0444, 1, False)
            move_event = received_id in (0x0464, 0x0466) and length == 14 and destination & 0x80
            if move_event:
                move_event = struct.unpack_from("<H", read_exact(length))[0] == 1
            if home_event or move_event:
                log(f"APT event 0x{received_id:04X}: {MOTION_EVENTS[received_id]}")
                if on_motion_event is not None:
                    on_motion_event(received_id)
                continue
        raise RuntimeError(f"Unexpected APT reply to 0x{request_id:04X}: "
                           f"message 0x{received_id:04X}, field {length}, "
                           f"destination 0x{destination:02X}, source 0x{source:02X}.")


def read_identity(read, write, log):
    payload = query(read, write, HARDWARE_INFO, log)
    log(f"APT RX identity fields {payload[:18].hex(' ')}")
    serial, model, _, firmware = struct.unpack_from("<I8sHI", payload)
    model = model.split(b"\0", 1)[0].decode("ascii", errors="replace").strip()
    if model != "TDC001":
        raise RuntimeError(f"Expected model TDC001, received {model!r}.")
    return model, serial, firmware


def read_status(read, write, log, *, on_motion_event=None):
    payload = query(read, write, DC_STATUS, log, on_motion_event=on_motion_event)
    channel, position, _, _, status = struct.unpack("<HiHhI", payload)
    if channel != 1:
        raise RuntimeError(f"Expected APT channel 1, received {channel}.")
    log(f"APT RX status {payload.hex(' ')}")
    return position, status


@contextmanager
def connect(serial, library=None):
    if library is not None:
        library = library.resolve()
    if sys.platform == "win32":
        path = library or Path(os.environ["SystemRoot"]) / "System32" / "ftd2xx.dll"
        dll = c.WinDLL(str(path))
    elif sys.platform.startswith("linux"):
        dll = c.CDLL(str(library or "libftd2xx.so"))
    else:
        raise RuntimeError("Direct APT currently supports Windows and Linux.")

    handle = c.c_void_p()
    dword = c.c_uint32
    dword_ptr = c.POINTER(dword)
    functions = [
        ("FT_OpenEx", (c.c_char_p, dword, c.POINTER(c.c_void_p))),
        ("FT_Close", (c.c_void_p,)),
        ("FT_SetBaudRate", (c.c_void_p, dword)),
        ("FT_SetDataCharacteristics", (c.c_void_p, c.c_ubyte, c.c_ubyte, c.c_ubyte)),
        ("FT_Purge", (c.c_void_p, dword)),
        ("FT_ResetDevice", (c.c_void_p,)),
        ("FT_SetFlowControl", (c.c_void_p, c.c_ushort, c.c_ubyte, c.c_ubyte)),
        ("FT_SetRts", (c.c_void_p,)),
        ("FT_SetTimeouts", (c.c_void_p, dword, dword)),
        ("FT_Read", (c.c_void_p, c.c_void_p, dword, dword_ptr)),
        ("FT_Write", (c.c_void_p, c.c_char_p, dword, dword_ptr)),
    ]
    if sys.platform.startswith("linux"):
        functions.append(("FT_SetVIDPID", (dword, dword)))
    for name, parameters in functions:
        function = getattr(dll, name)
        function.argtypes = parameters
        function.restype = dword

    def call(name, *args):
        code = getattr(dll, name)(*args)
        if code:
            raise RuntimeError(f"{name} failed with FTDI error {code}.")

    if sys.platform.startswith("linux"):
        call("FT_SetVIDPID", 0x0403, 0xFAF0)
    call("FT_OpenEx", serial, 1, c.byref(handle))  # FT_OPEN_BY_SERIAL_NUMBER
    try:
        # These configure the USB bridge as specified by Thorlabs, section 2.1.
        call("FT_SetBaudRate", handle, 115200)
        call("FT_SetDataCharacteristics", handle, 8, 0, 0)
        time.sleep(0.05)
        call("FT_Purge", handle, 3)
        time.sleep(0.05)
        call("FT_ResetDevice", handle)
        call("FT_SetFlowControl", handle, 0x0100, 0, 0)
        call("FT_SetRts", handle)
        call("FT_SetTimeouts", handle, 50, REPLY_TIMEOUT_MS)

        def read(length):
            buffer = c.create_string_buffer(length)
            received = dword()
            call("FT_Read", handle, buffer, length, c.byref(received))
            return buffer.raw[:received.value]

        def write(data):
            sent = dword()
            call("FT_Write", handle, data, len(data), c.byref(sent))
            if sent.value != len(data):
                raise RuntimeError(f"Incomplete APT request ({sent.value}/{len(data)} bytes).")

        yield read, write
    finally:
        call("FT_Close", handle)
