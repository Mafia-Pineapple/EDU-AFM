# Iteration 4: topology-optimised column

![Iteration 4: topology-optimised column](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

Iteration 2 with the bracing placed by a topology optimiser instead of by hand, using the same amount of plastic as iteration 3. The optimiser (density method, SIMP) works on the column's side profile with three load cases: a front-to-back and a vertical force at the carriage, and the motor swinging at its seat.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`frame_3d_print_orientation.step`](frame_3d_print_orientation.step) | 180 x 96 mm | 106 mm | 408 g | On its left side | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 96 x 55 mm | 82 mm | 49 g | Upside down, with the arm and ear flat on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

As iteration 2.

## Analysis

| Structure | Printed plastic | Front-to-back | Sideways | Vertical | First mode | Lean under own weight |
|---|---|---|---|---|---|---|
| Iteration 3, hand-braced | 405 g | 0.69 N/µm | 1.25 N/µm | 7.9 N/µm | 77 Hz | 1.2 µm |
| Iteration 4 | 408 g | 1.81 N/µm | 1.71 N/µm | 8.7 N/µm | 82 Hz | 0.6 µm |

From a linear finite-element model that treats printed PA6 as solid and isotropic (E = 2.4 GPa), assumes a 0.65 kg motor and gearbox, bonds every joint and fixes the base rigidly. Use these numbers to compare iterations, not as predicted stiffness.

## Notes and limits

- Because the optimiser works on the profile, the result is still one constant section and prints on its side without supports.
- It cannot add sideways stiffness; iteration 10 looks at that.
- This is the best all-printed frame and is kept as the comparison case for the extrusion design.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Front left](pictures/front_left.jpg)<br>*Front left* | ![Front right](pictures/front_right.jpg)<br>*Front right* |
| ![Printed parts laid out on the print bed](pictures/on_print_bed.jpg)<br>*Printed parts laid out on the print bed* | ![Rear left](pictures/rear_left.jpg)<br>*Rear left* |
| ![Rear right](pictures/rear_right.jpg)<br>*Rear right* | ![Side](pictures/side.jpg)<br>*Side* |
| ![Top](pictures/top.jpg)<br>*Top* |   |

![Topology optimisation of the column profile: the material layout it converged to](pictures/topopt.png)

*Topology optimisation of the column profile: the material layout it converged to. The analysis is a comparison between designs, not a prediction.*
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
