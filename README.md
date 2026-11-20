# EDU-AFM

An educational atomic force microscope. This branch is the front page: what the project is, which branch holds what, the layout render and the reference hardware manuals. It is kept minimal; the CAD models are on the `cad` branch and subsystem work happens on the branches below.

![Draft 1 layout render](Draft1/Draft1_Beauty.png)

Draft 1 (10 November 2026) is a layout of the available hardware for discussion. Confirm physical interfaces, clearances and cable routing before fabrication.

| Branch | What it is for |
| --- | --- |
| `main` | The front page: this overview, the layout render and the reference hardware manuals. Kept minimal; subsystem work happens on the branches below. |
| `coarse-approach` | Coarse approach: the vertical stage that brings the cantilever within the fine scanner's range, with its bench app code and tests under `software/coarse_approach`. |
| `app` | The bench app as a whole: the window, shared interface, the module pages, and features that cut across subsystems, such as the 3D scan viewer. |
| `nanopositioner` | The fine scanner that moves the sample under the tip during imaging, and its driver. |
| `demodulator` | Lock-in detection of the cantilever signal, giving amplitude and phase. |
| `cantilever-readout` | The deflection signal from the self-sensing cantilever's readout board. |
| `cad` | The overall mechanical CAD: the full assembly and the parts shared between subsystems. |

## Where the CAD went

The SolidWorks layout (`Draft 1.SLDASM`), the Thorlabs part models, the Red Pitaya and STM32 board models and the render passes are no longer on this branch. They are all on the [`cad` branch](../../tree/cad), unchanged.

## Reference documents kept here

Manufacturer manuals and dimension drawings for the hardware in the layout:

| Hardware | Documents |
| --- | --- |
| Thorlabs MTS50 translation stage | [manual](MTS50X-Documents/MTS50X-Manual.pdf), [catalogue pages](MTS50X-Documents/MTS50X-Catalog-Presentation.pdf), [drawing](MTS50X-Documents/MTS50X-CAD-PDF.pdf) |
| Thorlabs TDC001 motor controller | [APT manual](TDC001-Documents/TDC001-APT-Manual.pdf), [Kinesis manual](TDC001-Documents/TDC001-Kinesis-Manual.pdf), [additional information](TDC001-Documents/TDC001-Additional-Info.pdf), [drawing](TDC001-Documents/TDC001-CAD-PDF.pdf) |
| Thorlabs MAX302 flexure stage | [manual](MDT630B_M-Documents/MDT630B_M-MAX302/M-Manual.pdf), [drawing](MDT630B_M-Documents/MDT630B_M-MAX302/M-Auto-CAD-PDF.pdf) |
| Thorlabs MDT693B piezo controller | [manual](MDT630B_M-Documents/MDT630B_M-MDT693B-Manual.pdf), [drawing](MDT630B_M-Documents/MDT630B_M-MDT693B-Auto-CAD-PDF.pdf) |
| Thorlabs DRV3 | [manual](MDT630B_M-Documents/MDT630B_M-DRV3-Manual.pdf), [drawing](MDT630B_M-Documents/MDT630B_M-DRV3-Auto-CAD-PDF.pdf) |
| Thorlabs MB3030/M breadboard | [drawing](MB3030_M-Documents/MB3030_M-CAD-PDF.pdf) |
| Thorlabs LPH100 | [drawing](LPH100-Documents/LPH100-CAD-PDF.pdf) |
| Thorlabs XT66 rail and plates | [XT66-200](XT66-200-Documents/XT66-200-CAD-PDF.pdf), [XT66P1](XT66P1-Documents/XT66P1-CAD-PDF.pdf), [XT66P2/M](XT66P2_M-Documents/XT66P2_M-CAD-PDF.pdf) |
