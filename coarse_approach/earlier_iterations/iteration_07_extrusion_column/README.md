# Iteration 7: aluminium extrusion column

![Iteration 7: aluminium extrusion column](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

Iteration 2's layout with the printed upright replaced by a 170 mm length of 2040 aluminium extrusion standing on end, 20 mm face forward. The rail bolts to the front slot with M3 T-nuts. A flat printed base takes two M5 screws up into the column's end bores, and a printed cradle holds the motor and bolts to the column's side slots.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`base_3d_print_orientation.step`](base_3d_print_orientation.step) | 110 x 95 mm | 10 mm | 116 g | Flat, as it sits | No |
| [`cradle_3d_print_orientation.step`](cradle_3d_print_orientation.step) | 93 x 51 mm | 56 mm | 76 g | Side wall down | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 89 x 55 mm | 82 mm | 48 g | Upside down, with the arm and ear flat on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

2040 aluminium extrusion (170 mm, end bores tapped M5), MGN12H rail and carriage, NEMA 17 with 100:1 planetary gearbox, T8 lead screw and nut, shaft coupler, M3 and M5 T-nuts.

## Analysis

| Structure | Printed plastic | Front-to-back | Sideways | Vertical | First mode | Lean under own weight |
|---|---|---|---|---|---|---|
| Iteration 4, all printed | 408 g | 1.81 N/µm | 1.71 N/µm | 8.7 N/µm | 82 Hz | 0.6 µm |
| Iteration 7 | 193 g | 2.98 N/µm | 1.37 N/µm | 36.4 N/µm | 86 Hz | 0.4 µm |

From a linear finite-element model that treats printed PA6 as solid and isotropic (E = 2.4 GPa), assumes a 0.65 kg motor and gearbox, bonds every joint and fixes the base rigidly. Use these numbers to compare iterations, not as predicted stiffness. For this row the 136 g of extrusion is extra, and it is modelled as an equivalent bar with typical 2040 section properties.

## Notes and limits

- The joint between the column and the flat base limits the stiffness. Iteration 8 adds a collar there.
- Extrusion slot and bore sizes are typical 20-series values; check them against the extrusion you buy.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Front left](pictures/front_left.jpg)<br>*Front left* | ![Front right](pictures/front_right.jpg)<br>*Front right* |
| ![Rear left](pictures/rear_left.jpg)<br>*Rear left* | ![Rear right](pictures/rear_right.jpg)<br>*Rear right* |
| ![Top](pictures/top.jpg)<br>*Top* |   |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
