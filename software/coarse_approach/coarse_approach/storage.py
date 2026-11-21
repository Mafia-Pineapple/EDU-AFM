"""Local settings and data folders. No Qt imports; the caller supplies the base paths."""

import json
from pathlib import Path


THEMES = ("dark", "light")
CHART_MINUTES = (1, 5, 15)


class Store:
    def __init__(self, settings_dir, default_data_dir):
        self.settings_dir = Path(settings_dir)
        self.path = self.settings_dir / "settings.json"
        self.default_data_dir = Path(default_data_dir)

    def defaults(self):
        return {"mechanism": "simulated", "theme": "dark", "window": [1280, 800], "maximized": False,
                "data_dir": str(self.default_data_dir), "mechanisms": {}, "trials": {},
                "module": "home", "chart": {"visible": True, "minutes": 5}, "sidebar": True}

    def load(self):
        """Return saved settings. Any missing or invalid value falls back to its default."""
        state = self.defaults()
        try:
            saved = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return state
        if not isinstance(saved, dict):
            return state
        if isinstance(saved.get("mechanism"), str) and saved["mechanism"]:
            state["mechanism"] = saved["mechanism"]
        if saved.get("theme") in THEMES:
            state["theme"] = saved["theme"]
        if isinstance(saved.get("module"), str) and saved["module"]:
            state["module"] = saved["module"]
        chart = saved.get("chart")
        if (isinstance(chart, dict) and type(chart.get("visible")) is bool
                and type(chart.get("minutes")) is int and chart["minutes"] in CHART_MINUTES):
            state["chart"] = {"visible": chart["visible"], "minutes": chart["minutes"]}
        window = saved.get("window")
        if (isinstance(window, list) and len(window) == 2
                and all(type(side) is int and 200 <= side <= 10_000 for side in window)):
            state["window"] = window
        if type(saved.get("maximized")) is bool:
            state["maximized"] = saved["maximized"]
        if type(saved.get("sidebar")) is bool:
            state["sidebar"] = saved["sidebar"]
        if isinstance(saved.get("data_dir"), str) and saved["data_dir"].strip():
            state["data_dir"] = saved["data_dir"]
        for section in ("mechanisms", "trials"):        # one sub-section per mechanism key
            if isinstance(saved.get(section), dict):
                state[section] = {key: value for key, value in saved[section].items()
                                  if isinstance(key, str) and isinstance(value, dict)}
        return state

    def save(self, state):
        """Write atomically. Returns False if the settings could not be saved."""
        temporary = self.path.with_suffix(".tmp")
        try:
            self.settings_dir.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            temporary.replace(self.path)
        except OSError:
            return False
        return True

    def data_dir(self, state):
        return Path(state["data_dir"])

    def logs_dir(self, state):
        return self._folder(state, "logs")

    def trials_dir(self, state):
        return self._folder(state, "trials")

    def _folder(self, state, name):
        folder = self.data_dir(state) / name
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise OSError(f"The data folder {self.data_dir(state)} cannot be used: {exc}") from exc
        return folder


def import_legacy_tdc001(path):
    """Read the settings file written by the earlier tdc001_app.py, if one is present."""
    try:
        saved = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return saved if isinstance(saved, dict) else None
