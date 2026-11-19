# EDU-AFM

## This branch: `app`

The bench app as a whole: the window, shared interface, the module pages, and features that cut across subsystems, such as the 3D scan viewer.

The app code currently lives in [software/coarse_approach](software/coarse_approach/README.md), which already has placeholder pages for the other modules. Open questions that are not tied to one subsystem are written up in [docs](docs/); start with the [build decisions](docs/decisions.md) and the [3D viewer options](docs/3d-viewer-options.md).

| Branch | What it is for |
| --- | --- |
| `main` | The shared starting point: reference hardware documents and the layout draft. Kept minimal; subsystem work happens on the branches below. |
| `coarse-approach` | Coarse approach: the vertical stage that brings the cantilever within the fine scanner's range, with its bench app code and tests under `software/coarse_approach`. |
| `app` | The bench app as a whole: the window, shared interface, the module pages, and features that cut across subsystems, such as the 3D scan viewer. |
| `nanopositioner` | The fine scanner that moves the sample under the tip during imaging, and its driver. |
| `demodulator` | Lock-in detection of the cantilever signal, giving amplitude and phase. |
| `cantilever-readout` | The deflection signal from the self-sensing cantilever's readout board. |
| `cad` | The overall mechanical CAD: the full assembly and the parts shared between subsystems. |

SolidWorks layout and hardware references for the educational atomic force microscope.

## Draft 1 · 10 November 2026

- Open [Draft 1.SLDASM](Draft%201.SLDASM) in SolidWorks from the full checkout so the supplied parts are available.
- View the [assembly render](Draft1/Draft1_Beauty.png). The remaining images in [Draft1](Draft1/) are render passes for the same layout.
- The `*-Documents` folders contain the Thorlabs part models and drawings, with manuals where supplied. The [Red Pitaya](3D_STEM_125-14_v1.0/) and [STM32 MB1364](mb1364_bdp/) folders hold board reference models.

Draft 1 is a layout of available hardware for discussion. Confirm physical interfaces, clearances and cable routing before fabrication. Bench results and the coarse-approach project plan are maintained in the ERP engineering workspace.
