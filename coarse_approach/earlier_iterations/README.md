# Earlier iterations

Design directions that were modelled and then set aside in favour of the build candidate, [iteration 8C](../iteration_08C_solidworks_remodel/README.md). They are kept as a record of what was tried and why it was not taken further. Each folder still has its pictures, its printed parts as STEP files in 3D print orientation, and its notes.

| Iteration | Why it was set aside | STEP files |
|---|---|---|
| [Iteration 0: first layout](iteration_00_first_layout/README.md) | A first layout made for discussion; replaced by iteration 1. | 2 |
| [Iteration 1A: motor on top](iteration_01A_motor_on_top/README.md) | The softest frame analysed: first natural frequency 11 Hz. | 2 |
| [Iteration 1B: belt drive](iteration_01B_belt_drive/README.md) | Low stiffness: first natural frequency 26 Hz. | 2 |
| [Iteration 2: motor on the base](iteration_02_motor_on_base/README.md) | Column too soft front to back: 0.13 N/µm, 59 Hz. | 2 |
| [Iteration 3: braced column](iteration_03_braced_column/README.md) | Better (0.69 N/µm, 77 Hz), then overtaken by iterations 4 and 7. | 2 |
| [Iteration 4: topology-optimised column](iteration_04_topology_optimised_column/README.md) | The best all-printed frame (1.81 N/µm, 82 Hz). Kept as the comparison case. | 2 |
| [Iteration 5: motorising a bought dovetail stage](iteration_05_bought_dovetail_stage/README.md) | Depends on a bought dovetail stage. Not analysed. | 4 |
| [Iteration 6A: iteration 1A, topology optimised](iteration_06A_motor_on_top_optimised/README.md) | Iteration 1A optimised for a fair comparison: 54 Hz, still well short of iteration 4. | 2 |
| [Iteration 6B: iteration 1B, topology optimised](iteration_06B_belt_drive_optimised/README.md) | Iteration 1B optimised for a fair comparison: 57 Hz, still well short of iteration 4. | 2 |
| [Iteration 7: aluminium extrusion column](iteration_07_extrusion_column/README.md) | First aluminium extrusion column (2.98 N/µm, 86 Hz). Led directly to iteration 8. | 3 |
| [Iteration 9A: capstan (cord) drive, full drum](iteration_09A_capstan_drum/README.md) | Cord-drive exploration with much less travel. No stiffness analysis. | 7 |
| [Iteration 9B: capstan (cord) drive, full drum](iteration_09B_capstan_drum/README.md) | Cord-drive exploration with much less travel. No stiffness analysis. | 7 |
| [Iteration 9C: capstan (cord) drive, sector](iteration_09C_capstan_sector/README.md) | Cord-drive exploration with a sector instead of a drum. No stiffness analysis. | 8 |
| [Iteration 10: 3D topology study](iteration_10_3d_topology_study/README.md) | A 3D topology-optimisation study, not a design to build. | none |
| [Cantilever holder bracket, first version](holder_bracket/README.md) | First cantilever holder bracket. Replaced by the holder bracket in iteration 8C. | 1 |

Stiffness figures are front to back at the rail, from the comparison below.

## At a glance

Select a caption to open that iteration.

| | |
|---|---|
| ![](iteration_00_first_layout/preview.png)<br>[Iteration 0: first layout](iteration_00_first_layout/README.md) | ![](iteration_01A_motor_on_top/preview.png)<br>[Iteration 1A: motor on top](iteration_01A_motor_on_top/README.md) |
| ![](iteration_01B_belt_drive/preview.png)<br>[Iteration 1B: belt drive](iteration_01B_belt_drive/README.md) | ![](iteration_02_motor_on_base/preview.png)<br>[Iteration 2: motor on the base](iteration_02_motor_on_base/README.md) |
| ![](iteration_03_braced_column/preview.png)<br>[Iteration 3: braced column](iteration_03_braced_column/README.md) | ![](iteration_04_topology_optimised_column/preview.png)<br>[Iteration 4: topology-optimised column](iteration_04_topology_optimised_column/README.md) |
| ![](iteration_05_bought_dovetail_stage/preview.png)<br>[Iteration 5: motorising a bought dovetail stage](iteration_05_bought_dovetail_stage/README.md) | ![](iteration_06A_motor_on_top_optimised/preview.png)<br>[Iteration 6A: iteration 1A, topology optimised](iteration_06A_motor_on_top_optimised/README.md) |
| ![](iteration_06B_belt_drive_optimised/preview.png)<br>[Iteration 6B: iteration 1B, topology optimised](iteration_06B_belt_drive_optimised/README.md) | ![](iteration_07_extrusion_column/preview.png)<br>[Iteration 7: aluminium extrusion column](iteration_07_extrusion_column/README.md) |
| ![](iteration_09A_capstan_drum/preview.png)<br>[Iteration 9A: capstan (cord) drive, full drum](iteration_09A_capstan_drum/README.md) | ![](iteration_09B_capstan_drum/preview.png)<br>[Iteration 9B: capstan (cord) drive, full drum](iteration_09B_capstan_drum/README.md) |
| ![](iteration_09C_capstan_sector/preview.png)<br>[Iteration 9C: capstan (cord) drive, sector](iteration_09C_capstan_sector/README.md) | ![](iteration_10_3d_topology_study/preview.png)<br>[Iteration 10: 3D topology study](iteration_10_3d_topology_study/README.md) |
| ![](holder_bracket/preview.png)<br>[Cantilever holder bracket, first version](holder_bracket/README.md) |   |

## Analysis pictures

From a linear finite-element model with every joint bonded and the base fixed. Use them to compare iterations with each other; they are not predicted stiffness, and nothing has been measured.

![Stiffness at the rail and first natural frequency of each analysed iteration, from the same finite-element model.](../pictures/fea_comparison.png)

*Stiffness at the rail and first natural frequency of each analysed iteration, from the same finite-element model.*

![The first vibration mode of the analysed frames, with the motion exaggerated.](../pictures/fea_first_mode.png)

*The first vibration mode of the analysed frames, with the motion exaggerated.*

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
