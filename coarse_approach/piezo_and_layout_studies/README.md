# Piezo and layout studies

Concept mock-ups from 30 November and 1 December 2026, exploring two questions alongside the iteration 8C build candidate: can a low-voltage piezo stick-slip drive replace the geared stepper, and which way round should the stage sit (holder moving or sample moving; vertical, sideways or reclined)? All are modelled in CadQuery with placeholder bought parts; none has been printed.

| Folder | What it explores |
|---|---|
| [iteration_11_piezo_on_8C_column](iteration_11_piezo_on_8C_column/README.md) | piezo stick-slip drive on the 8C column |
| [iteration_12A_piezo_holder_down](iteration_12A_piezo_holder_down/README.md) | piezo stick-slip, holder moves down |
| [iteration_12B_piezo_sample_up](iteration_12B_piezo_sample_up/README.md) | piezo stick-slip, sample moves up |
| [iteration_13_sideways_approach](iteration_13_sideways_approach/README.md) | sideways approach |
| [iteration_14_vertical_scanner_fixed](iteration_14_vertical_scanner_fixed/README.md) | vertical, holder moves down, scanner fixed |
| [iteration_15_long_arm](iteration_15_long_arm/README.md) | the long arm |
| [iteration_16_reclined_on_wedge](iteration_16_reclined_on_wedge/README.md) | reclined 45 degrees on a wedge |
| [iteration_17_shorter_arm_on_2040](iteration_17_shorter_arm_on_2040/README.md) | the long arm, shorter, on the 2040 column |
| [iteration_18_reclined_stand](iteration_18_reclined_stand/README.md) | reclined stand with an electronics bay |
| [iteration_19_lengthened_liao_positioner](iteration_19_lengthened_liao_positioner/README.md) | Liao's nanopositioner with its Z unit lengthened to about 10 mm, tip fixed |

## How big is each move?

![Positioning stages from nanometres to centimetres](positioning_scale.png)

Each bar runs from a stage's smallest step to its full travel. The coarse stage has to land the tip inside the fine scanner's Z range; the shaded band is the largest safe coarse step. Ike's figures are from Liao et al., HardwareX 11 (2022), and Claudia's from Xia et al., Mechatronics 76 (2021), the MIT design; neither is a measurement of the team's builds.

## What the studies found

- A stick-slip drive on an MGN12C carriage needs a counter-spring whenever the axis is vertical or reclined (about 85 % of the moving weight) to step upward at 30 V or less. Turned sideways (iteration 13) it needs none.
- Moving the light cantilever holder and keeping the fine scanner still (iterations 13, 14, 18) keeps the scanner's wiring fixed and matches how MIT built theirs.
- A long arm off the slide (iterations 15 and 17) magnifies any rocking of the carriage at the tip; pushing near the rail, as 8C does, avoids it.
- Keeping Liao's own positioner and only lengthening its Z unit (iteration 19) keeps the moving part to about 6 g, light enough for Liao's stack to step up and down without a spring.

These come from a simple one-dimensional stick-slip model with assumed friction and stiffness, and from hand estimates. A bench test of the stick-slip drive on the MGN12 is planned before any of these is built.
