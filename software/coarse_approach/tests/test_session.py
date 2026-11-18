from pathlib import Path
import tempfile
from threading import Event, Lock
import time
import unittest

from coarse_approach.mechanisms.base import StopUnverified
from coarse_approach.mechanisms.simulated import Simulated
from coarse_approach.session import SessionCore


CUT_POWER = "STOP could not be verified: no reply. CUT POWER if the stage is moving."


class Recorder:
    def __init__(self):
        self.events = []
        self.lock = Lock()
        self.closed = Event()

    def __call__(self, kind, payload):
        with self.lock:
            self.events.append((kind, payload))
        if kind == "closed":
            self.closed.set()

    def kinds(self):
        with self.lock:
            return [kind for kind, _ in self.events]

    def payloads(self, wanted):
        with self.lock:
            return [payload for kind, payload in self.events if kind == wanted]

    def wait(self, wanted, count=1, timeout=5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if len(self.payloads(wanted)) >= count:
                return True
            time.sleep(0.005)
        return False


class FailingPoll(Simulated):
    polls_before_failure = 3

    def poll(self):
        self.polls_before_failure -= 1
        if self.polls_before_failure < 0:
            raise OSError("device gone")
        return super().poll()


class Tracked(Simulated):
    connects = 0
    disconnects = 0

    def connect(self):
        type(self).connects += 1
        return super().connect()

    def disconnect(self):
        type(self).disconnects += 1
        super().disconnect()


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.logs = Path(self.temp.name)
        self.recorder = Recorder()
        self.session = None

    def tearDown(self):
        if self.session is not None:
            self.session.close()
            self.session.join(5)

    def open(self, cls=Simulated, logs=None):
        self.session = SessionCore(lambda log: cls({}, log, seed=1), logs or self.logs,
                                   self.recorder, poll_seconds=0.01)
        self.session.start()
        return self.session

    def ready(self):
        self.assertTrue(self.recorder.wait("ready"))

    def test_connect_emits_log_path_connected_reading_ready_in_order(self):
        self.open()
        self.ready()
        kinds = [kind for kind in self.recorder.kinds() if kind not in ("log", "compensation")]
        self.assertEqual(kinds[:4], ["log_path", "connected", "reading", "ready"])
        self.assertTrue(self.recorder.payloads("ready")[0])

    def test_compensation_is_read_on_the_worker_and_emitted_after_connect(self):
        self.open()
        self.ready()
        self.assertEqual(self.recorder.payloads("compensation"), [None])

    def test_submit_runs_command_and_emits_started_then_finished_ok(self):
        session = self.open()
        self.ready()
        self.assertTrue(session.submit("Jog +500 counts", lambda stage, run: stage.jog(500, run)))
        self.assertTrue(self.recorder.wait("finished"))
        label, detail, ok = self.recorder.payloads("finished")[0]
        self.assertEqual(label, "Jog +500 counts")
        self.assertTrue(ok)
        self.assertIn("coordinate reached", detail)
        kinds = self.recorder.kinds()
        self.assertLess(kinds.index("started"), kinds.index("finished"))

    def test_submit_refused_while_command_running(self):
        session = self.open()
        self.ready()
        self.assertTrue(session.submit("long", lambda stage, run: stage.jog(50_000, run)))
        self.assertFalse(session.submit("second", lambda stage, run: stage.jog(500, run)))
        self.assertTrue(self.recorder.wait("finished"))
        self.assertEqual(len(self.recorder.payloads("started")), 1)

    def test_submit_refused_before_ready(self):
        session = SessionCore(lambda log: Simulated({}, log, seed=1), self.logs, self.recorder)
        self.session = session
        self.assertFalse(session.submit("early", lambda stage, run: stage.jog(500, run)))

    def test_submit_accepted_again_after_command_finishes(self):
        session = self.open()
        self.ready()
        session.submit("first", lambda stage, run: stage.jog(500, run))
        self.assertTrue(self.recorder.wait("finished"))
        deadline = time.monotonic() + 5
        accepted = False
        while time.monotonic() < deadline and not accepted:
            accepted = session.submit("second", lambda stage, run: stage.jog(500, run))
            time.sleep(0.01)
        self.assertTrue(accepted)
        self.assertTrue(self.recorder.wait("finished", 2))

    def test_stop_during_command_finishes_with_confirmed_stop_and_session_stays_open(self):
        session = self.open()
        self.ready()
        session.submit("long", lambda stage, run: stage.jog(50_000, run))
        self.assertTrue(self.recorder.wait("started"))
        session.stop()
        self.assertTrue(self.recorder.wait("finished"))
        _, detail, ok = self.recorder.payloads("finished")[0]
        self.assertFalse(ok)
        self.assertIn("controller confirmed Stop", detail)
        time.sleep(0.05)
        self.assertFalse(self.recorder.closed.is_set())
        self.assertEqual(self.recorder.payloads("fault"), [])

    def test_rejected_input_keeps_the_session_open(self):
        session = self.open()
        self.ready()
        session.submit("target", lambda stage, run: stage.move_to_mm(10, run))   # not homed
        self.assertTrue(self.recorder.wait("finished"))
        _, detail, ok = self.recorder.payloads("finished")[0]
        self.assertFalse(ok)
        self.assertIn("failed", detail)
        time.sleep(0.05)
        self.assertFalse(self.recorder.closed.is_set())

    def test_close_emits_closed_exactly_once_and_calls_disconnect(self):
        Tracked.connects = Tracked.disconnects = 0
        session = self.open(Tracked)
        self.ready()
        session.close()
        session.join(5)
        self.assertEqual(self.recorder.kinds().count("closed"), 1)
        self.assertEqual(self.recorder.kinds()[-1], "closed")
        self.assertEqual((Tracked.connects, Tracked.disconnects), (1, 1))

    def test_close_during_command_stops_it_first(self):
        session = self.open()
        self.ready()
        session.submit("long", lambda stage, run: stage.jog(50_000, run))
        self.assertTrue(self.recorder.wait("started"))
        session.close()
        session.join(5)
        self.assertTrue(self.recorder.closed.is_set())
        self.assertIn("controller confirmed Stop", self.recorder.payloads("finished")[0][1])

    def test_log_file_records_command_and_outcome_lines(self):
        session = self.open()
        self.ready()
        session.submit("Jog +500 counts", lambda stage, run: stage.jog(500, run))
        self.assertTrue(self.recorder.wait("finished"))
        session.close()
        session.join(5)
        path = self.recorder.payloads("log_path")[0]
        self.assertEqual(path.parent, self.logs)
        self.assertTrue(path.name.startswith("simulated_"))
        text = path.read_text(encoding="utf-8")
        self.assertIn("Command: Jog +500 counts · travel speed 100%", text)
        self.assertIn("Jog +500 counts · coordinate reached · last reading", text)

    # Review Focus 1: the cable is pulled.
    def test_transport_error_during_poll_ends_session_with_fault(self):
        session = self.open(FailingPoll)
        self.assertTrue(self.recorder.closed.wait(2))
        self.assertIn("device gone", self.recorder.payloads("fault")[0])
        self.assertEqual(self.recorder.kinds()[-1], "closed")
        session.join(2)

    def test_transport_error_during_command_ends_session_with_fault(self):
        def unplugged(stage, run):
            raise OSError("device gone")

        session = self.open()
        self.ready()
        session.submit("Jog", unplugged)
        self.assertTrue(self.recorder.closed.wait(2))
        self.assertIn("device gone", self.recorder.payloads("fault")[0])
        self.assertFalse(self.recorder.payloads("finished")[0][2])

    def test_stop_unverified_ends_session_and_fault_text_contains_cut_power(self):
        def runaway(stage, run):
            raise StopUnverified(CUT_POWER)

        session = self.open()
        self.ready()
        session.submit("Jog", runaway)
        self.assertTrue(self.recorder.closed.wait(2))
        self.assertEqual(self.recorder.payloads("fault")[0], CUT_POWER)

    def test_unexpected_error_in_command_ends_session_with_fault_not_silently(self):
        def buggy(stage, run):
            raise KeyError("oops")

        session = self.open()
        self.ready()
        session.submit("Jog", buggy)
        self.assertTrue(self.recorder.closed.wait(2))
        self.assertIn("oops", self.recorder.payloads("fault")[0])
        self.assertFalse(self.recorder.payloads("finished")[0][2])

    # Review Focus 3: the data folder cannot be written.
    def test_unwritable_logs_dir_fails_connect_without_calling_mechanism_connect(self):
        Tracked.connects = Tracked.disconnects = 0
        blocker = self.logs / "blocked"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        self.open(Tracked, logs=blocker)
        self.assertTrue(self.recorder.closed.wait(2))
        self.assertIn(str(blocker), self.recorder.payloads("fault")[0])
        self.assertEqual(Tracked.connects, 0)
        self.assertNotIn("connected", self.recorder.kinds())


if __name__ == "__main__":
    unittest.main()
