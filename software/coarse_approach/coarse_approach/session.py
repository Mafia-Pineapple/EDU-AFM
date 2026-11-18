"""One connection to one mechanism, run on a worker thread. No Qt imports.

The session polls the mechanism, runs one command at a time, writes the session log,
and reports everything through emit(kind, payload), always from the worker thread:

    ("log_path", Path)   ("log", str)          ("connected", Connection)
    ("reading", Reading) ("ready", bool)       ("started", label)
    ("finished", (label, detail, ok))          ("fault", str)
    ("compensation", int or None)              once, after connecting
    ("closed", None)     always last, exactly once
"""

from datetime import datetime, timezone
from pathlib import Path
from queue import Empty, Queue
import subprocess
from threading import Event, Lock, Thread

from .mechanisms.base import Run, Stopped, StopUnverified


class SessionCore:
    POLL_SECONDS = 0.25

    def __init__(self, make, logs_dir, emit, *, poll_seconds=None):
        self._emit = emit
        self._logs_dir = Path(logs_dir)
        self._poll_seconds = self.POLL_SECONDS if poll_seconds is None else poll_seconds
        self._commands = Queue()
        self._close = Event()
        self._stop = Event()
        self._lock = Lock()
        self._ready = False
        self._busy = False
        self._stream = None
        self._early = []
        self._log_failed = False
        self.mechanism = make(self.log)
        self._thread = Thread(target=self._run, name="mechanism-session", daemon=True)

    # Called from any thread ---------------------------------------------------

    def start(self):
        self._thread.start()

    def submit(self, label, command):
        """Queue a command. Refused unless the mechanism is ready and nothing else is running."""
        with self._lock:
            if not self._ready or self._busy or self._close.is_set():
                return False
            self._busy = True
        self._stop.clear()
        self._commands.put((label, command))
        return True

    def stop(self):
        """Cancel the running command. The session stays open if the stop is confirmed."""
        with self._lock:
            if self._busy:
                self._stop.set()

    def close(self):
        self._close.set()

    def join(self, timeout=None):
        if self._thread.is_alive():
            self._thread.join(timeout)

    def log(self, message, visible=True):
        if visible:
            self._emit("log", message)
        line = f"{datetime.now(timezone.utc).isoformat(timespec='milliseconds')} {message}"
        if self._stream is None:
            self._early.append(line)
        elif not self._log_failed:
            try:
                print(line, file=self._stream)
            except OSError as exc:
                self._log_failed = True
                self._emit("fault", f"Could not write the session log: {exc}")
                self._close.set()

    # Worker thread ------------------------------------------------------------

    def _run(self):
        try:
            try:
                self._logs_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                path = self._logs_dir / f"{self.mechanism.description.key}_{stamp}.log"
                stream = path.open("x", encoding="utf-8", buffering=1)
            except OSError as exc:
                self._emit("fault", f"Could not save the session log in {self._logs_dir}: {exc}")
                return
            with stream:
                for line in self._early:
                    print(line, file=stream)
                self._early.clear()
                self._stream = stream
                self._emit("log_path", path)
                self.log(f"Log: {path}")
                try:
                    self._serve()
                except StopUnverified as exc:
                    self.log(f"Error: {exc}", False)
                    self._emit("fault", str(exc))
                except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
                    self.log(f"Error: {exc}")
                    self._emit("fault", str(exc))
                except Exception as exc:
                    # A bug must end the session visibly, never leave a dead worker behind a live window.
                    message = f"Unexpected error, session ended: {type(exc).__name__}: {exc}"
                    self.log(f"Error: {message}", False)
                    self._emit("fault", message)
                finally:
                    try:
                        self.mechanism.disconnect()
                    except (OSError, RuntimeError) as exc:
                        self.log(f"Disconnect reported: {exc}", False)
                    self.log("Session ended.", False)
                    self._stream = None
        finally:
            with self._lock:
                self._ready = False
                self._busy = False
            self._emit("closed", None)

    def _serve(self):
        connection = self.mechanism.connect()
        self._emit("connected", connection)
        if not connection.motion_permitted:
            self.log(f"Motion locked. {connection.reason}")
        # Read here, on the worker, so the window never talks to the controller itself.
        self._emit("compensation", self.mechanism.compensation())
        previous = None
        while not self._close.is_set():
            reading = self.mechanism.poll()
            self._emit("reading", reading)
            self._record(reading)
            ready = bool(connection.motion_permitted and reading.enabled and not reading.fault
                         and not reading.moving and not (reading.low_limit and reading.high_limit))
            with self._lock:
                self._ready = ready
            if ready != previous:
                self._emit("ready", ready)
                previous = ready
            try:
                label, command = self._commands.get(timeout=self._poll_seconds)
            except Empty:
                continue
            try:
                self._execute(label, command)
            finally:
                with self._lock:
                    self._ready = False
                    self._busy = False
            previous = None

    def _record(self, reading):
        description = self.mechanism.description
        self.log(f"{reading.native} {description.native_unit} | {reading.note} · {reading.reference.value} · "
                 f"{description.low_name} {'active' if reading.low_limit else 'clear'} · "
                 f"{description.high_name} {'active' if reading.high_limit else 'clear'} · {reading.raw}", False)

    def _execute(self, label, command):
        last = None

        def on_reading(reading):
            nonlocal last
            last = reading
            self._emit("reading", reading)
            self._record(reading)

        def finish(detail, ok):
            summary = f"{label} · {detail}"
            if last is not None:
                summary += (f" · last reading {last.native:,} "
                            f"{self.mechanism.description.native_unit}, {last.raw}")
            self.log(summary)
            self._emit("finished", (label, detail, ok))

        run = Run(cancelled=lambda: self._close.is_set() or self._stop.is_set(), on_reading=on_reading)
        self._emit("started", label)
        self.log(f"Command: {label} · travel speed {self.mechanism.speed_percent}%")
        try:
            result = command(self.mechanism, run)
        except Stopped as stopped:
            on_reading(stopped.reading)
            finish("controller confirmed Stop", False)
        except ValueError as exc:
            # Rejected before anything moved; the session carries on.
            finish(f"failed · {exc}", False)
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            finish(f"failed · {exc}", False)
            raise
        except Exception as exc:
            finish(f"failed · unexpected {type(exc).__name__}: {exc}", False)
            raise
        else:
            last = result.reading
            finish(result.detail, True)
