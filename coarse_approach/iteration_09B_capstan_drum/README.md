# Iteration 9B: capstan (cord) drive, full drum

![Iteration 9B: capstan (cord) drive, full drum](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

Iteration 8's column, rail and carriage plate with the gearbox replaced by a single-stage capstan reduction on top of the column. A plain NEMA 17 hangs from a printed top bracket behind the column, shaft up; a small drum on its shaft drives a large drum on the lead screw through a pretensioned cord. The screw hangs from a 608 bearing in the bracket. A capstan's output turns less than one revolution, so motorised travel is short and the gross height is set by hand with the knob on top of the screw.

This variant uses a 0.9 degree motor and a 1 mm lead for a finer step, and its output drum has a cord groove for each run and a tensioner post.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`foot_3d_print_orientation.step`](foot_3d_print_orientation.step) | 70 x 95 mm | 70 mm | 144 g | Upright, as it stands | No |
| [`top_bracket_3d_print_orientation.step`](top_bracket_3d_print_orientation.step) | 85 x 95 mm | 45 mm | 101 g | Upside down, top face on the bed | No |
| [`output_drum_3d_print_orientation.step`](output_drum_3d_print_orientation.step) | 102 x 102 mm | 24 mm | 108 g | Flat, axis vertical | No |
| [`input_drum_3d_print_orientation.step`](input_drum_3d_print_orientation.step) | 14 x 14 mm | 17 mm | 1 g | Flat, axis vertical | No |
| [`knob_3d_print_orientation.step`](knob_3d_print_orientation.step) | 26 x 26 mm | 10 mm | 6 g | Flat | No |
| [`encoder_bracket_3d_print_orientation.step`](encoder_bracket_3d_print_orientation.step) | 22 x 42 mm | 24 mm | 14 g | On its end | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 89 x 55 mm | 82 mm | 48 g | Upside down, with the arm and ear flat on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

2040 aluminium extrusion (170 mm), MGN12H rail and carriage, NEMA 17 (0.9 degree, no gearbox), T8 lead screw with a 1 mm lead and nut, 608 bearing, shaft collar, about 1 m of 1.5 mm low-creep Dyneema cord (DM20 if available), T-nuts.

## Analysis

| Reduction | Motorised travel | Per full step | Per 1/16 microstep |
|---|---|---|---|
| 9.0:1 | 0.83 mm | 0.28 µm | 0.017 µm |

Arithmetic from the model. No structural analysis has been run on this iteration.

## Notes and limits

- Assembly order matters because the drum covers the screws beneath it: bracket to column, motor to bracket, then bearing, screw and collar, then drums and cord. The drum's windows line up with those screws.
- About ten times coarser per step than the geared stepper, and it needs a manual height adjustment. It removes tooth backlash.
- Drawn as a comparison case; whether it is worth building depends on a reversal-loss measurement.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Capstan close-up](pictures/capstan_close.jpg)<br>*Capstan close-up* | ![Front left](pictures/front_left.jpg)<br>*Front left* |
| ![Front right](pictures/front_right.jpg)<br>*Front right* | ![Rear left](pictures/rear_left.jpg)<br>*Rear left* |
| ![Rear right](pictures/rear_right.jpg)<br>*Rear right* | ![Top](pictures/top.jpg)<br>*Top* |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
