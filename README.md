# EDU-AFM

An educational atomic force microscope.

| Draft 1 | Draft 2 |
| --- | --- |
| ![Draft 1: layout of the available hardware](images/draft-1.png) | ![Draft 2: the coarse-approach stage modelled in SolidWorks](images/draft-2.png) |
| **Draft 1, 10 November 2026.** A layout of the available hardware, made for discussion. | **Draft 2, 20 November 2026.** The vertical coarse-approach stage as modelled in SolidWorks: an aluminium extrusion column carrying a linear rail, with a geared stepper driving a lead screw. |

Both are models. Nothing shown here has been printed, assembled or measured yet.

## What is in this repository

| Where | What it holds |
| --- | --- |
| [`coarse_approach/`](coarse_approach/README.md) | The vertical coarse-approach stage, which brings the cantilever within the fine scanner's range. Every design iteration so far, each with a picture, its printed parts as STEP files in 3D print orientation, and notes on how to print it, what the analysis showed and its limits. Draft 2 is [iteration 8C](coarse_approach/iteration_08C_solidworks_remodel/README.md). |
| [`app` branch](../../tree/app) | The bench app: the window, the module pages and the coarse-approach driver, with its tests. |
