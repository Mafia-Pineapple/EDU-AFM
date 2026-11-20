# EDU-AFM bench app

This branch holds the bench app for the educational atomic force microscope: the window, the shared interface, the module pages, and features that cut across subsystems, such as the 3D scan viewer. The hardware design work is on the [`main` branch](../../tree/main).

The app code lives in [software/coarse_approach](software/coarse_approach/README.md). Coarse approach is the module that is built; the other modules have placeholder pages. Open questions that are not tied to one subsystem are written up in [docs](docs/); start with the [build decisions](docs/decisions.md) and the [3D viewer options](docs/3d-viewer-options.md).

| Branch | What it is for |
| --- | --- |
| `main` | The project front page and the coarse-approach stage design: every iteration with pictures and printable STEP files. |
| `app` | This branch: the bench app and its documents. |
