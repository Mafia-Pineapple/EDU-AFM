# Coarse approach: printed parts by iteration

The vertical coarse-approach stage of the educational AFM lowers the cantilever holder towards the sample until the fine scanner's range can take over. This folder holds every design iteration so far.

Each iteration folder contains the printed parts as STEP files, already turned to their **3D print orientation**, and a README covering what the iteration is, how to print it, what the analysis showed, and its limits.

Open a folder to see its picture and details.

| Iteration | Folder | STEP files |
|---|---|---|
| Iteration 0: first layout | [iteration_00_first_layout](iteration_00_first_layout/README.md) | 2 |
| Iteration 1A: motor on top | [iteration_01A_motor_on_top](iteration_01A_motor_on_top/README.md) | 2 |
| Iteration 1B: belt drive | [iteration_01B_belt_drive](iteration_01B_belt_drive/README.md) | 2 |
| Iteration 2: motor on the base | [iteration_02_motor_on_base](iteration_02_motor_on_base/README.md) | 2 |
| Iteration 3: braced column | [iteration_03_braced_column](iteration_03_braced_column/README.md) | 2 |
| Iteration 4: topology-optimised column | [iteration_04_topology_optimised_column](iteration_04_topology_optimised_column/README.md) | 2 |
| Iteration 5: motorising a bought dovetail stage | [iteration_05_bought_dovetail_stage](iteration_05_bought_dovetail_stage/README.md) | 4 |
| Iteration 6A: iteration 1A, topology optimised | [iteration_06A_motor_on_top_optimised](iteration_06A_motor_on_top_optimised/README.md) | 2 |
| Iteration 6B: iteration 1B, topology optimised | [iteration_06B_belt_drive_optimised](iteration_06B_belt_drive_optimised/README.md) | 2 |
| Iteration 7: aluminium extrusion column | [iteration_07_extrusion_column](iteration_07_extrusion_column/README.md) | 3 |
| Iteration 8: extrusion column with printed reinforcement (build candidate) | [iteration_08_extrusion_with_printed_reinforcement](iteration_08_extrusion_with_printed_reinforcement/README.md) | 10 |
| Iteration 9A: capstan (cord) drive, full drum | [iteration_09A_capstan_drum](iteration_09A_capstan_drum/README.md) | 7 |
| Iteration 9B: capstan (cord) drive, full drum | [iteration_09B_capstan_drum](iteration_09B_capstan_drum/README.md) | 7 |
| Iteration 9C: capstan (cord) drive, sector | [iteration_09C_capstan_sector](iteration_09C_capstan_sector/README.md) | 8 |
| Iteration 10: 3D topology study | [iteration_10_3d_topology_study](iteration_10_3d_topology_study/README.md) | none |
| Cantilever holder bracket (all iterations) | [holder_bracket](holder_bracket/README.md) | 1 |
| Iteration 8C: SolidWorks remodel of the build candidate | [iteration_08C_solidworks_remodel](iteration_08C_solidworks_remodel/README.md) | 5 |

**Iteration 8 is the build candidate**, and iteration 8C is its SolidWorks remodel. Iteration 4 is kept as the all-printed comparison case.

## Shared assumptions

- Guide: MGN12H rail and carriage. Mounting: M6 on a 25 mm breadboard grid.
- Payload: a cantilever holder of 2.5 to 2.75 g, on a four-hole M2 pattern, 25 mm square.
- Printer and material: a 256 mm bed, PA6. Dry the filament, print enclosed, and use a brim on long parts.
- Target: repeatability better than 2 µm when approaching from one direction. This has not been measured.

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
