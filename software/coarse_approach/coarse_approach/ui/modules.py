"""The modules of the instrument that the app's header menu offers.

Only coarse approach is built. The others are planned subsystems; their pages are
placeholders and are not connected to any hardware. What is written here about their
hardware comes from the part documents in this repository and the team's interface
notes, and says plainly where something is not confirmed.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Module:
    key: str
    name: str
    summary: str
    planned: tuple = ()                 # what a not-yet-built module is expected to offer; empty when built
    device: str = ""                    # short name of what the module would connect to
    connection: str = ""                # how it would connect, and what "stop" would mean for it
    stop_label: Optional[str] = None    # this module's equivalent of Stop, or None if nothing can be stopped

    @property
    def built(self):
        return not self.planned

    @property
    def menu_text(self):
        return self.name if self.built else f"{self.name}  ·  planned"


HOME = Module("home", "Home", "Overview of the instrument's modules.")

COARSE = Module(
    "coarse", "Coarse approach",
    "Brings the cantilever within the fine scanner's range: jog, home, go to a target, run trials.",
)

PLANNED = (
    Module(
        "nanopositioner", "Nanopositioner",
        "The fine scanner that moves the sample under the tip during imaging.",
        planned=("Per-axis drive voltage readouts",
                 "Scan range, speed and line settings",
                 "Image and line profile shown together",
                 "Stop-now and finish-this-frame controls"),
        device="Piezo controller",
        connection=("The reference hardware in this repository is a Thorlabs MAX302 flexure stage driven by an "
                    "MDT693B three-channel open-loop piezo controller. That controller appears as a USB serial "
                    "port and takes text commands, so this module can have the same Connect button as coarse "
                    "approach, with Zero outputs in place of Stop. The team's own scanner and its "
                    "microcontroller interface are not confirmed."),
        stop_label="Zero outputs",
    ),
    Module(
        "demodulator", "Demodulator",
        "Lock-in detection of the cantilever signal, giving amplitude and phase.",
        planned=("Amplitude and phase readouts",
                 "Frequency sweep with a resonance marker",
                 "Reference frequency, gain and filter settings"),
        device="FPGA demodulator",
        connection=("Demodulation runs on an FPGA whose exact board is not confirmed. A Red Pitaya STEM 125-14 "
                    "model is in this repository; a board of that kind is normally reached over the network, so "
                    "Connect would take an address. Nothing moves, so Stop here would mean stopping acquisition."),
        stop_label="Stop acquisition",
    ),
    Module(
        "cantilever", "Cantilever readout",
        "The deflection signal from the self-sensing cantilever's readout board.",
        planned=("Readout signal level and offset",
                 "Bias and gain settings",
                 "Signal check before approach"),
        device="Readout board",
        connection=("The cantilevers are self-sensing (piezoresistive and piezoelectric), each on its own readout "
                    "board carried by the coarse stage. Their signal goes to the demodulator, and no separate "
                    "connection to the PC is confirmed, so this module may read through the demodulator. "
                    "Nothing moves, so there is no Stop."),
        stop_label=None,
    ),
)

MODULES = (HOME, COARSE, *PLANNED)
BY_KEY = {module.key: module for module in MODULES}
