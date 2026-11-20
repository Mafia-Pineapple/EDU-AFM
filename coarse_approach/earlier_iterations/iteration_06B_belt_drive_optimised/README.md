# Iteration 6B: iteration 1B, topology optimised

![Iteration 6B: iteration 1B, topology optimised](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

Iteration 1B's frame with bracing added behind the upright by the same optimiser as iteration 4, until the frame weighs the same as iteration 4's. Every hole and interface is unchanged, so it takes the same bought parts and carriage plate. It exists to compare the layouts on equal plastic.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`frame_3d_print_orientation.step`](frame_3d_print_orientation.step) | 195 x 144 mm | 64 mm | 409 g | On its side, one side face on the bed | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 82 x 33 mm | 53 mm | 36 g | On its side, one side face on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

As iteration 1B.

## Analysis

| Structure | Printed plastic | Front-to-back | Sideways | Vertical | First mode | Lean under own weight |
|---|---|---|---|---|---|---|
| Iteration 1B | 312 g | 0.03 N/µm | 0.65 N/µm | 3.4 N/µm | 26 Hz | 86.5 µm |
| Iteration 6B | 409 g | 0.38 N/µm | 1.02 N/µm | 6.0 N/µm | 57 Hz | 10.0 µm |
| Iteration 4, motor on base | 408 g | 1.81 N/µm | 1.71 N/µm | 8.7 N/µm | 82 Hz | 0.6 µm |

From a linear finite-element model that treats printed PA6 as solid and isotropic (E = 2.4 GPa), assumes a 0.65 kg motor and gearbox, bonds every joint and fixes the base rigidly. Use these numbers to compare iterations, not as predicted stiffness.

## Notes and limits

- The bracing helps a great deal, but on equal plastic the motor-on-base layout (iteration 4) is still stiffer.
- The hanging motor occupies the space behind the upper upright, so the optimiser could only add material below it.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Front right](pictures/front_right.jpg)<br>*Front right* | ![Rear left](pictures/rear_left.jpg)<br>*Rear left* |
| ![Side](pictures/side.jpg)<br>*Side* |   |

![Topology optimisation of the profile for the belt-drive layout](pictures/topopt_B.png)

*Topology optimisation of the profile for the belt-drive layout. The analysis is a comparison between designs, not a prediction.*
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
