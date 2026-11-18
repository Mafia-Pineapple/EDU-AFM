import json
from pathlib import Path
import tempfile
import unittest

from coarse_approach.storage import Store, import_legacy_tdc001


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = Store(self.root / "settings", self.root / "data")

    def test_missing_file_gives_defaults(self):
        state = self.store.load()
        self.assertEqual(state["mechanism"], "simulated")
        self.assertEqual(state["theme"], "dark")
        self.assertEqual(state["window"], [1100, 720])
        self.assertEqual(state["data_dir"], str(self.root / "data"))
        self.assertEqual(state["mechanisms"], {})
        self.assertEqual(state["module"], "home")
        self.assertIs(state["sidebar"], True)
        self.assertEqual(state["chart"], {"visible": True, "minutes": 5})

    def test_round_trip(self):
        state = self.store.load()
        state["theme"] = "light"
        state["mechanisms"]["tdc001"] = {"span_counts": 1_283_536}
        state["trials"]["tdc001"] = {"target": "25"}
        self.assertTrue(self.store.save(state))
        self.assertEqual(self.store.load(), state)

    def test_corrupt_json_gives_defaults(self):
        (self.root / "settings").mkdir()
        (self.root / "settings" / "settings.json").write_text("{not json", encoding="utf-8")
        self.assertEqual(self.store.load()["theme"], "dark")

    def test_non_object_json_gives_defaults(self):
        (self.root / "settings").mkdir()
        (self.root / "settings" / "settings.json").write_text("[1, 2]", encoding="utf-8")
        self.assertEqual(self.store.load()["mechanism"], "simulated")

    def test_wrong_types_fall_back_per_key(self):
        (self.root / "settings").mkdir()
        (self.root / "settings" / "settings.json").write_text(json.dumps({
            "theme": 7, "window": "big", "mechanism": "tdc001", "mechanisms": {"tdc001": {"a": 1}, "x": 3},
            "data_dir": "",
        }), encoding="utf-8")
        state = self.store.load()
        self.assertEqual(state["theme"], "dark")
        self.assertEqual(state["window"], [1100, 720])
        self.assertEqual(state["mechanism"], "tdc001")
        self.assertEqual(state["mechanisms"], {"tdc001": {"a": 1}})
        self.assertEqual(state["data_dir"], str(self.root / "data"))

    def test_module_and_chart_round_trip_and_fall_back(self):
        state = self.store.load()
        state["module"] = "coarse"
        state["chart"] = {"visible": False, "minutes": 15}
        self.store.save(state)
        self.assertEqual(self.store.load()["module"], "coarse")
        self.assertEqual(self.store.load()["chart"], {"visible": False, "minutes": 15})
        state["sidebar"] = False
        self.store.save(state)
        self.assertIs(self.store.load()["sidebar"], False)
        state["sidebar"] = "no"
        state["module"] = 5
        state["chart"] = {"visible": "yes", "minutes": 7}
        self.store.save(state)
        self.assertEqual(self.store.load()["module"], "home")
        self.assertIs(self.store.load()["sidebar"], True)
        self.assertEqual(self.store.load()["chart"], {"visible": True, "minutes": 5})

    def test_save_is_atomic_and_leaves_no_tmp(self):
        self.store.save(self.store.load())
        self.assertEqual([path.name for path in (self.root / "settings").iterdir()], ["settings.json"])

    def test_save_returns_false_when_directory_unwritable(self):
        blocker = self.root / "blocked"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        store = Store(blocker, self.root / "data")
        self.assertFalse(store.save(store.load()))

    def test_logs_and_trials_dirs_are_created(self):
        state = self.store.load()
        self.assertTrue(self.store.logs_dir(state).is_dir())
        self.assertEqual(self.store.trials_dir(state), self.root / "data" / "trials")
        self.assertTrue(self.store.trials_dir(state).is_dir())

    def test_logs_dir_error_names_the_path(self):
        blocker = self.root / "blocked"
        blocker.write_text("a file, not a folder", encoding="utf-8")
        state = self.store.load()
        state["data_dir"] = str(blocker)
        with self.assertRaises(OSError) as caught:
            self.store.logs_dir(state)
        self.assertIn(str(blocker), str(caught.exception))

    def test_import_legacy_reads_span(self):
        legacy = self.root / "tdc001_bench_settings.json"
        legacy.write_text(json.dumps({"jog_counts": [500, 2500, 10000, 50000],
                                      "span_counts": 1283536, "travel_speed_percent": 100}), encoding="utf-8")
        self.assertEqual(import_legacy_tdc001(legacy)["span_counts"], 1_283_536)

    def test_import_legacy_missing_or_invalid_returns_none(self):
        self.assertIsNone(import_legacy_tdc001(self.root / "absent.json"))
        bad = self.root / "bad.json"
        bad.write_text("[]", encoding="utf-8")
        self.assertIsNone(import_legacy_tdc001(bad))


if __name__ == "__main__":
    unittest.main()
