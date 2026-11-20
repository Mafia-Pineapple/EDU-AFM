# Iteration 2: motor on the base

![Iteration 2: motor on the base](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

The motor is the heaviest part, so it stands on the base beside the upright with its shaft pointing up. A coupler joins it straight to the lead screw, which runs up beside the rail, and the carriage plate reaches around the upright with an arm that carries the nut. No belt. Overall height drops from about 295 mm to 180 mm.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`frame_3d_print_orientation.step`](frame_3d_print_orientation.step) | 180 x 96 mm | 106 mm | 314 g | On its left side | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 96 x 55 mm | 82 mm | 49 g | Upside down, with the arm and ear flat on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

MGN12H rail (100 mm) and carriage, NEMA 17 with 100:1 planetary gearbox, T8 lead screw and nut, shaft coupler.

## Analysis

| Structure | Printed plastic | Front-to-back | Sideways | Vertical | First mode | Lean under own weight |
|---|---|---|---|---|---|---|
| Iteration 2 | 314 g | 0.13 N/µm | 0.69 N/µm | 5.9 N/µm | 59 Hz | 1.4 µm |

From a linear finite-element model that treats printed PA6 as solid and isotropic (E = 2.4 GPa), assumes a 0.65 kg motor and gearbox, bonds every joint and fixes the base rigidly. Use these numbers to compare iterations, not as predicted stiffness.

The carriage plate on its own: the nut seat moves 33.95 µm per newton of screw force, the holder end 0.017 µm, and its first mode is 164 Hz.

## Notes and limits

- The screw pushes on the carriage about 47 mm to the side of the rail and 22 mm behind the upright's face, so the drive is off-centre.
- The plate's side arm is soft (see the figure above). Stiffen it before relying on this layout.
- The lowest vibration mode is the motor swinging from its shelf, because its lower end is free.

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
