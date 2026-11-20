# EDU-AFM Coarse Approach

A Windows bench app for the vertical coarse-approach subsystem of the educational AFM. It drives a coarse-approach mechanism, shows its position and limit switches live, and runs repeatability trials that are saved as CSV files.

It is general purpose: the window and the trial runner talk to a mechanism driver, so the same tests can be run on each mechanism being compared. Two drivers are included:

- **TDC001 / MTS50**, the commercial Thorlabs reference stage.
- **Simulated stage**, which needs no hardware. Use it to learn the app or to demonstrate it.

For pictures of every page with the controls explained, see the [app tour](../../docs/app-tour.md). `python tools/make_screenshots.py` regenerates it from the running app.

## Status

Every hardware path has been tested against simulated controller replies only. **The app has not been run against the real TDC001.** Work through the [bench checklist](#bench-checklist-not-yet-done) before relying on it.

## Run it

From this folder, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m coarse_approach
```

Python 3.10 or newer on Windows. For the TDC001, close Thorlabs Kinesis first; the app talks to the controller directly through the FTDI D2XX driver that Kinesis installs.

## Build the .exe

```powershell
.\build.ps1
```

This produces `dist\EDU-AFM Coarse Approach\EDU-AFM Coarse Approach.exe`. Copy the whole `dist\EDU-AFM Coarse Approach` folder to use it on another PC; Python is not needed there. `dist`, `build` and `.venv` are git-ignored.

## Modules

The tabs across the top switch module, and the logo goes **Home**. The row under the tabs holds the current module's pages on the left and its own connection controls on the right. Home shows the status of each component (ready, not connected, moving, fault, or not built) and holds the app-wide settings: theme and data folder.

The coarse approach Control page has the 3D view on the left with the position history under it, and the live reading, jog controls, target and speed on the right. The 3D view draws a scan as a surface that can be rotated and zoomed. No scanner is connected to the app yet, so its only source is a simulated sample: **Run scan** fills it in line by line, and nothing it shows is instrument data. The jog controls are a round dial: the upper half jogs toward the top and the lower half toward the bottom, with the smallest step nearest the centre and the largest on the rim. Home is the hub, and the buttons beside the dial run to either end.

**Coarse approach** is the only module that is built. Its mechanism picker, Connect button and simulation banner appear only on its own pages. Its STOP button also appears on every other page while a command is running, so a move can always be stopped.

**Nanopositioner**, **Demodulator** and **Cantilever readout** are placeholders marked "planned". They show no readings and are not connected to any hardware; their Connect and stop controls are disabled. Each page says how the module is expected to connect, based on the part documents in this repository and the team's interface notes:

| Module | Expected hardware | Connect | Its "stop" |
| --- | --- | --- | --- |
| Nanopositioner | Thorlabs MAX302 flexure stage with an MDT693B piezo controller is the reference hardware; the team's own scanner interface is not confirmed. | USB serial, text commands | Zero outputs |
| Demodulator | An FPGA; the exact board is not confirmed. A Red Pitaya model is in the repository. | Network address | Stop acquisition |
| Cantilever readout | Self-sensing (piezoresistive and piezoelectric) cantilever readout boards. | No separate PC connection confirmed; may read through the demodulator | None, nothing moves |

They are defined in `coarse_approach/ui/modules.py`.

## Using it

1. Pick a mechanism in the header and select **Connect**, then choose **Coarse approach** from the module dropdown.
2. **Home both ends** measures the travel between the two limit switches. Targets in millimetres, bounded jogs and trials need this once per connection.
3. Jog, move to an end, or type a target. **STOP** is in the header on every page; **Esc** and **Space** also stop a running command.
4. On **Trials**, set up a run and select **Start trials**.

The **Position history** chart shows the last 1, 5 or 15 minutes and can be hidden; it keeps recording while hidden.

The app asks for confirmation before the first motion of a connection and before every full-travel command.

Millimetres are **nominal**: an estimate from the switch-to-switch span over the stage's nominal travel. They are not an independent measurement of position.

## Trials

| Type | What it does |
| --- | --- |
| Same direction | Backs off by the set distance, then approaches the target from the same side every repeat. |
| Reversal | Approaches the same target alternately from each side. |

After each approach the app waits for three identical idle readings, holds for the dwell time, and records the reading at the start and the end of the dwell.

Each run writes one file, `trials_<mechanism>_<type>_<UTC time>.csv`. The first ten columns match `positioning_trials_template.csv` used by the MATLAB analysers:

| Column | Meaning |
| --- | --- |
| `direction` | `1` if the final approach increased position, `-1` if it decreased. |
| `commanded_position_um` | The target on the nominal scale. |
| `measured_position_um`, `reference_uncertainty_k2_um` | **Left blank on purpose.** Fill these from an independent displacement instrument. Until then the MATLAB analyser rejects the file, so encoder-only data cannot be mistaken for evidence. |
| `valid` | `0` for a trial interrupted by Stop, a limit, or an error; the reason is in `notes`. |
| `settled_native`, `dwell_end_native` | The controller's own reading after settling and after the dwell. |
| `settle_error_native` | Settled minus commanded, in the mechanism's native unit. |
| `compensation_native` | The controller's backlash compensation in force during the trial. |
| `raw_status`, `command_utc`, `settled_utc`, `dwell_end_utc`, `speed_percent`, `native_unit`, `commanded_native`, `reference` | The controller status word, UTC timestamps, travel speed, and how the position was referenced. |

The target and both back-off points must be inside the travel, not on a limit switch, and the back-off must be at least 0.05 mm. A trial whose reading shows a limit, a fault or motion at the end of the dwell is written with `valid` 0.

### Backlash compensation (TDC001)

The bench TDC001 reports 246 counts of backlash compensation. With compensation on, the controller is expected to finish moves from the same side whichever way the trial backs off, so a reversal trial would be measuring the compensated result. The Trials page offers:

- **Leave as found** (default). Nothing is written to the controller.
- **Set to zero for this run.** The app writes zero, checks the readback, runs the trials, and restores the original value, including after Stop or an error where communication allows. If the value cannot be restored the session ends, and both the fault line and the session log say that compensation may be left at 0. If the app is killed or the USB cable is pulled during such a run, the controller keeps 0: check the value in Kinesis before the next run.

## Where things are saved

- Settings: `%APPDATA%\EDU-AFM\CoarseApproach\settings.json`
- Session logs and trial files: `Documents\EDU-AFM Coarse Approach\logs` and `\trials`. Change the folder under Home, Settings.

On first run the app offers to import `tdc001_bench_settings.json` (the measured span from the earlier bench script) if that file is in the folder it is started from.

## Tests

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -t .
```

## Add a mechanism

1. Create a class in `coarse_approach/mechanisms/` that subclasses `Mechanism` from `base.py`. `simulated.py` is the shortest complete example.
2. Register it in `coarse_approach/mechanisms/__init__.py`.
3. Add a contract test for it in `tests/test_contract.py`.

The window, session and trial runner need no changes. A driver can add its own buttons to the Control page through `extra_actions()`; the STM32 firmware's `ARM`, `DISARM`, `CLEAR` and `ZERO` commands are the intended use.

## Layout

| Path | Purpose |
| --- | --- |
| `coarse_approach/mechanisms/base.py` | The driver interface. |
| `coarse_approach/mechanisms/tdc001/` | The TDC001 driver. `tdc001_*.py` and `read_tdc001.py` are copies of the bench scripts with only their import lines changed; the hashes of the originals are in `__init__.py`. `driver.py` and `backlash.py` are new. |
| `coarse_approach/session.py` | The worker thread that owns the connection and writes the session log. |
| `coarse_approach/trials.py` | Trial sequencing and CSV output. |
| `coarse_approach/storage.py` | Settings and data folders. |
| `coarse_approach/ui/` | The window. |

## Bench checklist (not yet done)

Do these in order on the real stage, with the stage secured and a hand at the power switch.

1. Close Kinesis. Connect. Compare the counts, status word and limit badges with the earlier `tdc001_app.py` at the same position.
2. One smallest jog away from the nearer limit. Check the direction and the distance.
3. Start a larger jog and press **STOP**. Check the stage stops and the log says the controller confirmed it.
4. **Home both ends.** Compare the measured span with the earlier 1,283,536 counts.
5. A 3-repeat same-direction trial with compensation left as found.
6. Only then, a 3-repeat run with compensation set to zero. Open the session log and confirm it shows the compensation going from 246 to 0 before the run and back to 246 after it.
