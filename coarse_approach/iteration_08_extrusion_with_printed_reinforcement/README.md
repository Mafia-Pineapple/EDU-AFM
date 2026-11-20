# Iteration 8: extrusion column with printed reinforcement (build candidate)

![Iteration 8: extrusion column with printed reinforcement (build candidate)](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

The build candidate. The extrusion carries the rail; every printed part exists to hold that column still or to add feedback and metrology.

- **Foot:** base plate with a collar wrapping the column's left and rear faces (six M5 T-nut screws) and three buttress ribs. Two more M5 screws come up into the end bores.
- **Cradle:** holds the motor under a shelf, bolts to the column's right-hand slots and screws down to the foot. Pads and a pinch screw hold the motor's lower end.
- **Encoder bracket:** holds an AS5311 linear magnetic encoder beside the carriage plate, reading a strip on the plate's edge.
- **Top cap:** clamps an 8 mm indicator stem over the carriage plate for repeatability tests.

Two drive variants are given: `geared_stepper` (NEMA 17 with 100:1 gearbox, the selected drive) and `bus_servo` (Feetech STS3215, a bench-trial alternative).

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`geared_stepper/foot_3d_print_orientation.step`](geared_stepper/foot_3d_print_orientation.step) | 110 x 95 mm | 70 mm | 167 g | Upright, as it stands | No |
| [`geared_stepper/cradle_3d_print_orientation.step`](geared_stepper/cradle_3d_print_orientation.step) | 93 x 51 mm | 56 mm | 78 g | Side wall down | No |
| [`geared_stepper/encoder_bracket_3d_print_orientation.step`](geared_stepper/encoder_bracket_3d_print_orientation.step) | 22 x 42 mm | 24 mm | 14 g | On its end | No |
| [`geared_stepper/top_cap_3d_print_orientation.step`](geared_stepper/top_cap_3d_print_orientation.step) | 24 x 68 mm | 14 mm | 23 g | Flat, as it sits | No |
| [`geared_stepper/carriage_plate_3d_print_orientation.step`](geared_stepper/carriage_plate_3d_print_orientation.step) | 89 x 55 mm | 82 mm | 48 g | Upside down, with the arm and ear flat on the bed | No |
| [`bus_servo/foot_3d_print_orientation.step`](bus_servo/foot_3d_print_orientation.step) | 120 x 95 mm | 70 mm | 179 g | Upright, as it stands | No |
| [`bus_servo/cradle_3d_print_orientation.step`](bus_servo/cradle_3d_print_orientation.step) | 43 x 51 mm | 56 mm | 50 g | Side wall down | No |
| [`bus_servo/encoder_bracket_3d_print_orientation.step`](bus_servo/encoder_bracket_3d_print_orientation.step) | 22 x 42 mm | 24 mm | 14 g | On its end | No |
| [`bus_servo/top_cap_3d_print_orientation.step`](bus_servo/top_cap_3d_print_orientation.step) | 24 x 68 mm | 14 mm | 23 g | Flat, as it sits | No |
| [`bus_servo/carriage_plate_3d_print_orientation.step`](bus_servo/carriage_plate_3d_print_orientation.step) | 89 x 55 mm | 82 mm | 48 g | Upside down, with the arm and ear flat on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

2040 aluminium extrusion (170 mm, end bores tapped M5), MGN12H rail and carriage, T8 lead screw and nut, shaft coupler, M3 and M5 T-nuts, M3 heat-set inserts, and either a NEMA 17 with 100:1 planetary gearbox or a Feetech STS3215 servo. Optional: AS5311 encoder with a 1.0 mm pole-pitch strip, a 0.001 mm digital indicator.

## Analysis

| Structure | Printed plastic | Front-to-back | Sideways | Vertical | First mode | Lean under own weight |
|---|---|---|---|---|---|---|
| Iteration 4, all printed | 408 g | 1.81 N/µm | 1.71 N/µm | 8.7 N/µm | 82 Hz | 0.6 µm |
| Iteration 7, flat base | 193 g | 2.98 N/µm | 1.37 N/µm | 36.4 N/µm | 86 Hz | 0.4 µm |
| Iteration 8 | 247 g | 5.26 N/µm | 1.99 N/µm | 44.3 N/µm | 86 Hz | 0.2 µm |

From a linear finite-element model that treats printed PA6 as solid and isotropic (E = 2.4 GPa), assumes a 0.65 kg motor and gearbox, bonds every joint and fixes the base rigidly. Use these numbers to compare iterations, not as predicted stiffness. For the extrusion rows the 136 g of extrusion is extra.

The carriage plate on its own: the nut seat moves 26.20 µm per newton of screw force, the holder end 0.015 µm, and its first mode is 200 Hz.

## Notes and limits

- On a 0.5 mm lead the geared stepper gives 0.025 µm per full step; the servo gives 0.12 µm per encoder count, and its step mode covers about 7 turns.
- The model's screw and nut are still an 8 mm lead-screw size, not a 0.5 mm lead part.
- The servo's body size and the encoder board's size are from memory, and how the servo is fixed in its cradle is not designed.
- The carriage plate's side arm is soft and should be stiffened.
- Fit the foot to the column first, then the cradle, then the motor.
- The analysis leaves the motor's lower end free, so the pinch-screw restraint is not credited.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![NEMA 17 geared front left](pictures/nema17_geared_front_left.jpg)<br>*NEMA 17 geared front left* | ![NEMA 17 geared front right](pictures/nema17_geared_front_right.jpg)<br>*NEMA 17 geared front right* |
| ![NEMA 17 geared rear left](pictures/nema17_geared_rear_left.jpg)<br>*NEMA 17 geared rear left* | ![NEMA 17 geared rear right](pictures/nema17_geared_rear_right.jpg)<br>*NEMA 17 geared rear right* |
| ![Structure only, rear left](pictures/structure_rear_left.jpg)<br>*Structure only, rear left* | ![STS3215 servo front left](pictures/sts3215_front_left.jpg)<br>*STS3215 servo front left* |
| ![STS3215 servo front right](pictures/sts3215_front_right.jpg)<br>*STS3215 servo front right* | ![STS3215 servo rear left](pictures/sts3215_rear_left.jpg)<br>*STS3215 servo rear left* |
| ![STS3215 servo rear right](pictures/sts3215_rear_right.jpg)<br>*STS3215 servo rear right* |   |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
