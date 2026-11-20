# Iteration 3: braced column

![Iteration 3: braced column](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

Iteration 2 with the upright closed into a braced column: a diagonal web inside the box behind the upright, a sloping back wall above the shelf, and a top cap. The bracing was drawn by hand as constant sections.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`frame_3d_print_orientation.step`](frame_3d_print_orientation.step) | 180 x 96 mm | 106 mm | 404 g | On its left side | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 96 x 55 mm | 82 mm | 49 g | Upside down, with the arm and ear flat on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

As iteration 2.

## Analysis

| Structure | Printed plastic | Front-to-back | Sideways | Vertical | First mode | Lean under own weight |
|---|---|---|---|---|---|---|
| Iteration 2, no bracing | 314 g | 0.13 N/µm | 0.69 N/µm | 5.9 N/µm | 59 Hz | 1.4 µm |
| Iteration 3 | 405 g | 0.69 N/µm | 1.25 N/µm | 7.9 N/µm | 77 Hz | 1.2 µm |

From a linear finite-element model that treats printed PA6 as solid and isotropic (E = 2.4 GPa), assumes a 0.65 kg motor and gearbox, bonds every joint and fixes the base rigidly. Use these numbers to compare iterations, not as predicted stiffness.

## Notes and limits

- About five times stiffer front-to-back than iteration 2 for roughly 90 g more plastic.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Front left](pictures/front_left.jpg)<br>*Front left* | ![Front right](pictures/front_right.jpg)<br>*Front right* |
| ![Printed parts laid out on the print bed](pictures/on_print_bed.jpg)<br>*Printed parts laid out on the print bed* | ![Rear left](pictures/rear_left.jpg)<br>*Rear left* |
| ![Rear right](pictures/rear_right.jpg)<br>*Rear right* | ![Side](pictures/side.jpg)<br>*Side* |
| ![Top](pictures/top.jpg)<br>*Top* |   |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
