# Iteration 1A: motor on top

![Iteration 1A: motor on top](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

The conventional layout: an L-shaped frame, the rail on the upright, and the geared motor on a shelf at the top driving the lead screw straight down through a coupler, in front of the carriage.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`frame_3d_print_orientation.step`](frame_3d_print_orientation.step) | 210 x 144 mm | 64 mm | 302 g | On its side, one side face on the bed | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 82 x 33 mm | 53 mm | 36 g | On its side, one side face on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

MGN12H rail (100 mm) and carriage, NEMA 17 with 100:1 planetary gearbox, T8 lead screw and nut, shaft coupler.

## Analysis

| Structure | Printed plastic | Front-to-back | Sideways | Vertical | First mode | Lean under own weight |
|---|---|---|---|---|---|---|
| Iteration 1A | 302 g | 0.05 N/µm | 0.90 N/µm | 3.9 N/µm | 11 Hz | 79.7 µm |
| Same layout, optimised (6A) | 408 g | 0.67 N/µm | 1.27 N/µm | 9.0 N/µm | 54 Hz | 3.1 µm |

From a linear finite-element model that treats printed PA6 as solid and isotropic (E = 2.4 GPa), assumes a 0.65 kg motor and gearbox, bonds every joint and fixes the base rigidly. Use these numbers to compare iterations, not as predicted stiffness.

The carriage plate on its own: the nut seat moves 0.75 µm per newton of screw force, the holder end 0.001 µm, and its first mode is 1428 Hz.

## Notes and limits

- The frame is one constant cross-section, so it prints lying on its side with no supports and the layers run along the upright.
- Every hole is horizontal in that orientation.
- The motor sits high on a 10 mm nylon upright, which is why the first mode is low. Iteration 2 moves it to the base.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Front left](pictures/front_left.jpg)<br>*Front left* | ![Front right](pictures/front_right.jpg)<br>*Front right* |
| ![Printed parts laid out on the print bed](pictures/on_print_bed.jpg)<br>*Printed parts laid out on the print bed* | ![Rear left](pictures/rear_left.jpg)<br>*Rear left* |
| ![Side](pictures/side.jpg)<br>*Side* |   |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
