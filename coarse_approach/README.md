# Coarse approach

The vertical coarse-approach stage of the educational AFM lowers the cantilever holder towards the sample until the fine scanner's range can take over.

## Build candidate: iteration 8C (Draft 2)

![Iteration 8C assembly in SolidWorks](iteration_08C_solidworks_remodel/preview.png)

An aluminium extrusion column carrying a linear rail, a geared stepper driving a lead screw, and a carriage plate whose side arm carries the nut. The cantilever holder bracket hangs below the carriage. Modelled by hand in SolidWorks with the fasteners in place and the assembly fully mated.

**[Open iteration 8C](iteration_08C_solidworks_remodel/README.md)** for the printed parts as STEP files in 3D print orientation, pictures from every view, and a first-pass stiffness analysis of each printed part.

| Folder | What it is | STEP files |
|---|---|---|
| [iteration_08C_solidworks_remodel](iteration_08C_solidworks_remodel/README.md) | Iteration 8C: SolidWorks remodel of the build candidate. The current design, including the current cantilever holder bracket. | 5 |
| [iteration_08_extrusion_with_printed_reinforcement](iteration_08_extrusion_with_printed_reinforcement/README.md) | Iteration 8: extrusion column with printed reinforcement (build candidate). The scripted design that 8C was remodelled from, with the frame stiffness analysis. | 0 |

## Why this direction

Several directions were modelled and the frames were compared with the same finite-element model. The extrusion column with printed reinforcement (iteration 8) came out stiffest: about 5.3 N/µm front to back at the rail and a first natural frequency of 86 Hz, against 1.8 N/µm and 82 Hz for the best all-printed frame. Iteration 8C keeps that layout; its assembly has not been through the frame analysis itself.

![Stiffness and first natural frequency of each analysed iteration](pictures/fea_comparison.png)

*From a linear finite-element model with every joint bonded and the base fixed. Use it to compare iterations with each other; it is not predicted stiffness, and nothing has been measured.*

## Earlier iterations

Everything that led here is kept in **[earlier_iterations/](earlier_iterations/README.md)**: iterations 0 to 7, the capstan-drive explorations (9A to 9C), the 3D topology study (10) and the first holder bracket. Each still has its pictures, STEP files and notes.

## Piezo and layout studies

Concept mock-ups exploring a low-voltage piezo stick-slip drive and other stage layouts (sideways, reclined, holder or sample moving, a long arm) are in **[piezo_and_layout_studies/](piezo_and_layout_studies/README.md)**, with a chart of every positioning stage from nanometres to centimetres. Iteration 8C remains the build candidate.

## Shared assumptions

- Guide: MGN12H rail and carriage. Mounting: M6 on a 25 mm breadboard grid.
- Payload: a cantilever holder of 2.5 to 2.75 g, on a four-hole M2 pattern, 25 mm square.
- Printer and material: a 256 mm bed, PA6. Dry the filament, print enclosed, and use a brim on long parts.
- Target: repeatability better than 2 µm when approaching from one direction. This has not been measured.

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
