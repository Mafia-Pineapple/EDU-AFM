"""Where bundled files live, from source and from the packaged build."""

from pathlib import Path
import sys


def asset(name):
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "coarse_approach" / "assets" / name
    return Path(__file__).resolve().parents[1] / "assets" / name
