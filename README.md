# EDU-AFM

An educational atomic force microscope. This branch is the shared starting point: reference hardware documents and the layout draft. It is kept minimal; subsystem work happens on the branches below.

| Branch | What it is for |
| --- | --- |
| `main` | The shared starting point: reference hardware documents and the layout draft. Kept minimal; subsystem work happens on the branches below. |
| `coarse-approach` | Coarse approach: the vertical stage that brings the cantilever within the fine scanner's range, with its bench app code and tests under `software/coarse_approach`. |
| `app` | The bench app as a whole: the window, shared interface, the module pages, and features that cut across subsystems, such as the 3D scan viewer. |
| `nanopositioner` | The fine scanner that moves the sample under the tip during imaging, and its driver. |
| `demodulator` | Lock-in detection of the cantilever signal, giving amplitude and phase. |
| `cantilever-readout` | The deflection signal from the self-sensing cantilever's readout board. |
| `cad` | The overall mechanical CAD: the full assembly and the parts shared between subsystems. |
