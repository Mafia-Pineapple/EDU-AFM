"""Capture eight read-only snapshots from the AFM bench TDC001."""

import argparse
import csv
import ctypes as c
from datetime import datetime, timezone
from pathlib import Path
import os
import subprocess
import sys
import time


USB_SERIAL = b"83812081"
KINESIS_DIR = Path(r"C:\Program Files\Thorlabs\Kinesis")
DLL_NAME = "Thorlabs.MotionControl.TCube.DCServo.dll"
KINESIS_EXE = "Thorlabs.MotionControl.Kinesis.exe"
POLL_MS = 250
REPLY_TIMEOUT_MS = 750
SAMPLE_COUNT = 8
CSV_COLUMNS = (
    "timestamp_utc", "usb_serial", "model", "internal_serial", "firmware_raw",
    "position_counts", "status_hex", "last_reply_age_ms",
)


class HardwareInfo(c.Structure):
    _pack_ = 1
    _fields_ = [
        ("serial_number", c.c_uint32),
        ("model_number", c.c_char * 8),
        ("type", c.c_uint16),
        ("firmware_version", c.c_uint32),
        ("notes", c.c_char * 48),
        ("device_data", c.c_uint8 * 12),
        ("hardware_version", c.c_uint16),
        ("modification_state", c.c_uint16),
        ("num_channels", c.c_int16),
    ]


def load_sdk():
    sdk = c.CDLL(str(KINESIS_DIR / DLL_NAME))
    serial = c.c_char_p
    for name, result, args in (
        ("TLI_BuildDeviceList", c.c_short, []),
        ("TLI_GetDeviceListByTypeExt", c.c_short, [c.POINTER(c.c_char), c.c_uint32, c.c_int]),
        ("CC_Open", c.c_short, [serial]),
        ("CC_Close", None, [serial]),
        ("CC_GetHardwareInfoBlock", c.c_short, [serial, c.POINTER(HardwareInfo)]),
        ("CC_EnableLastMsgTimer", None, [serial, c.c_bool, c.c_int32]),
        ("CC_StartPolling", c.c_bool, [serial, c.c_int]),
        ("CC_StopPolling", None, [serial]),
        ("CC_CheckConnection", c.c_bool, [serial]),
        ("CC_TimeSinceLastMsgReceived", c.c_bool, [serial, c.POINTER(c.c_int64)]),
        ("CC_GetPosition", c.c_int, [serial]),
        ("CC_GetStatusBits", c.c_uint32, [serial]),
    ):
        function = getattr(sdk, name)
        function.restype = result
        function.argtypes = args
    return sdk


def require_success(result, operation):
    if result != 0:
        raise RuntimeError(f"{operation} failed (Kinesis error {result}).")


def read_controller(sdk, diagnostics, pause=time.sleep):
    return list(iter_controller(sdk, diagnostics, pause=pause))


def iter_controller(sdk, diagnostics, *, serial=USB_SERIAL, sample_count=SAMPLE_COUNT,
                    poll_ms=POLL_MS, pause=time.sleep):
    serial_text = serial.decode("ascii")
    require_success(sdk.TLI_BuildDeviceList(), "USB device scan")
    devices = c.create_string_buffer(4096)
    require_success(sdk.TLI_GetDeviceListByTypeExt(devices, len(devices), 83), "T-Cube lookup")
    if serial not in devices.value.split(b","):
        raise RuntimeError(f"TDC001 USB serial {serial_text} was not found.")
    require_success(sdk.CC_Open(serial), f"Opening controller {serial_text}")

    try:
        info = HardwareInfo()
        require_success(sdk.CC_GetHardwareInfoBlock(serial, c.pointer(info)), "Reading hardware identity")
        model = info.model_number.decode("ascii", errors="replace").strip()
        if model != "TDC001":
            raise RuntimeError(f"Expected model TDC001, received {model!r}.")
        print(f"{model} USB serial {serial_text}, internal serial {info.serial_number} "
              f"(0x{info.serial_number:08X}), firmware raw {info.firmware_version}.", file=diagnostics)
        if info.serial_number != int(USB_SERIAL):
            print("Warning: The USB and internal serial numbers differ.", file=diagnostics)

        sdk.CC_EnableLastMsgTimer(serial, True, REPLY_TIMEOUT_MS)
        if not sdk.CC_StartPolling(serial, poll_ms):
            raise RuntimeError("Kinesis could not start position and status polling.")

        try:
            # Let startup replies age out before trusting the polling cache.
            pause(1.0)
            for index in range(sample_count):
                if index:
                    pause(poll_ms / 1000)
                if not sdk.CC_CheckConnection(serial):
                    raise RuntimeError("Controller disconnected during polling.")
                age = c.c_int64(-1)
                if not sdk.CC_TimeSinceLastMsgReceived(serial, c.pointer(age)):
                    raise RuntimeError("Kinesis could not check the age of the last reply.")
                if not 0 <= age.value < REPLY_TIMEOUT_MS:
                    raise RuntimeError(f"Timed out waiting for a controller reply (age {age.value} ms).")
                yield (
                    datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                    serial_text, model, info.serial_number, info.firmware_version,
                    sdk.CC_GetPosition(serial), f"0x{sdk.CC_GetStatusBits(serial):08X}", age.value,
                )
        finally:
            sdk.CC_StopPolling(serial)
    finally:
        sdk.CC_Close(serial)


def write_csv(stream, readings):
    writer = csv.writer(stream)
    writer.writerow(CSV_COLUMNS)
    writer.writerows(readings)


def self_check():
    from io import StringIO
    from unittest.mock import Mock, call

    def fill_device_list(buffer, size, device_type):
        assert size == len(buffer) and device_type == 83
        buffer.value = b"83000002,83812081,"
        return 0

    def fill_info(serial, pointer):
        assert serial == USB_SERIAL
        pointer.contents.model_number = b"TDC001"
        pointer.contents.serial_number = 0x83000001
        pointer.contents.firmware_version = 65543
        return 0

    def fresh_reply(serial, pointer):
        pointer.contents.value = reply_age
        return True

    reply_age = 42
    assert c.sizeof(HardwareInfo) == 84 and HardwareInfo.firmware_version.offset == 14
    sdk = Mock()
    sdk.TLI_BuildDeviceList.return_value = 0
    sdk.TLI_GetDeviceListByTypeExt.side_effect = fill_device_list
    sdk.CC_Open.return_value = 0
    sdk.CC_GetHardwareInfoBlock.side_effect = fill_info
    sdk.CC_StartPolling.return_value = True
    sdk.CC_CheckConnection.return_value = True
    sdk.CC_TimeSinceLastMsgReceived.side_effect = fresh_reply
    sdk.CC_GetPosition.return_value = 0
    sdk.CC_GetStatusBits.return_value = 0xB0344100
    diagnostics = StringIO()
    csv_data = StringIO()
    pause = Mock()
    write_csv(csv_data, read_controller(sdk, diagnostics, pause))
    rows = list(csv.DictReader(StringIO(csv_data.getvalue())))
    assert len(rows) == 8
    assert datetime.fromisoformat(rows[0]["timestamp_utc"]).utcoffset().total_seconds() == 0
    assert rows[0]["position_counts"] == "0" and rows[-1]["status_hex"] == "0xB0344100"
    assert rows[0]["usb_serial"] == "83812081" and rows[0]["internal_serial"] == "2197815297"
    assert "serial numbers differ" in diagnostics.getvalue()
    assert pause.call_args_list == [call(1.0)] + [call(0.25)] * 7
    assert sdk.mock_calls[-2:] == [call.CC_StopPolling(USB_SERIAL), call.CC_Close(USB_SERIAL)]

    sdk.reset_mock()
    sdk.CC_CheckConnection.side_effect = [True, False]
    try:
        read_controller(sdk, StringIO(), Mock())
    except RuntimeError as exc:
        assert "disconnected" in str(exc)
    else:
        raise AssertionError("Simulated disconnection was accepted.")
    sdk.CC_GetPosition.assert_called_once_with(USB_SERIAL)
    assert sdk.mock_calls[-2:] == [call.CC_StopPolling(USB_SERIAL), call.CC_Close(USB_SERIAL)]

    sdk.reset_mock()
    sdk.CC_CheckConnection.side_effect = None
    reply_age = REPLY_TIMEOUT_MS
    try:
        read_controller(sdk, StringIO(), Mock())
    except RuntimeError as exc:
        assert "Timed out" in str(exc)
    else:
        raise AssertionError("Stale replies were accepted.")
    sdk.CC_GetPosition.assert_not_called()
    assert sdk.mock_calls[-2:] == [call.CC_StopPolling(USB_SERIAL), call.CC_Close(USB_SERIAL)]


def require_kinesis_closed():
    if sys.platform != "win32":
        return
    tasklist = Path(os.environ["SystemRoot"]) / "System32" / "tasklist.exe"
    tasks = subprocess.check_output(
        [str(tasklist), "/FI", f"IMAGENAME eq {KINESIS_EXE}", "/FO", "CSV", "/NH"],
        text=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if KINESIS_EXE.lower() in tasks.lower():
        raise RuntimeError("Close Kinesis before opening the controller from this script.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--self-check", action="store_true", help="Test with simulated replies and no device access.")
    mode.add_argument("--stage-disconnected", action="store_true",
                      help="Run after closing Kinesis and physically disconnecting the stage with power off.")
    options = parser.parse_args()
    if options.self_check:
        self_check()
        print("PASS: eight CSV rows, serial mismatch warning, polling interval, timeout and disconnect cleanup.")
        return 0

    try:
        if sys.platform != "win32" or c.sizeof(c.c_void_p) != 8:
            raise RuntimeError("Run with 64-bit Python on Windows.")
        require_kinesis_closed()
        with os.add_dll_directory(str(KINESIS_DIR)):
            readings = read_controller(load_sdk(), sys.stderr)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        output = Path(__file__).resolve().with_name(f"tdc001_{stamp}.csv")
        with output.open("x", encoding="utf-8", newline="") as stream:
            write_csv(stream, readings)
    except (OSError, RuntimeError, subprocess.SubprocessError, AttributeError) as exc:
        print(f"TDC001 read failed: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("TDC001 read cancelled.", file=sys.stderr)
        return 130

    print(f"Saved {len(readings)} readings to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
