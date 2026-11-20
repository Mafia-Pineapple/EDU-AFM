# EDU-AFM

An educational atomic force microscope.

| Draft 1 | Draft 2 |
| --- | --- |
| ![Draft 1: layout of the available hardware](images/draft-1.png) | ![Draft 2: the coarse-approach stage modelled in SolidWorks](images/draft-2.png) |
| **Draft 1, 10 November 2026.** A layout of the available hardware, made for discussion. | **Draft 2, 20 November 2026.** The vertical coarse-approach stage as modelled in SolidWorks: an aluminium extrusion column carrying a linear rail, with a geared stepper driving a lead screw. |

Both are models. Nothing shown here has been printed, assembled or measured yet.

## The bench app

![The bench app's control page, showing a simulated scan](images/app-control.png)

The app that drives the coarse stage, shown here connected to its simulated stage. Every page is pictured and explained in the [app tour](../../blob/app/docs/app-tour.md) on the `app` branch.

## What is in this repository

| Where | What it holds |
| --- | --- |
| [`coarse_approach/`](coarse_approach/README.md) | The vertical coarse-approach stage, which brings the cantilever within the fine scanner's range. The build candidate first, with pictures from every view, its printed parts as STEP files in 3D print orientation, and a first-pass stiffness analysis. The earlier iterations are kept in a subfolder with their own pictures, STEP files and notes. Draft 2 is [iteration 8C](coarse_approach/iteration_08C_solidworks_remodel/README.md). |
| [`app` branch](../../tree/app) | The bench app: the window, the module pages and the coarse-approach driver, with its tests. |
