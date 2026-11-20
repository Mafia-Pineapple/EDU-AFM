# Iteration 9C: capstan (cord) drive, sector

![Iteration 9C: capstan (cord) drive, sector](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

The capstan in the form used on cord-driven robot joints: the output is a pie-slice of a drum, not a full circle. That allows a larger radius, so more reduction in one stage, and lets the drive sit low beside the column. A printed deck stands on the foot and bolts to the column's right-hand slots; the motor hangs under it and the lead screw stands in a bearing in its top. The sector is clamped to the screw and swings 90 degrees over the deck, to the right and rear.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`foot_3d_print_orientation.step`](foot_3d_print_orientation.step) | 177 x 112 mm | 70 mm | 278 g | Upright, as it stands | No |
| [`deck_3d_print_orientation.step`](deck_3d_print_orientation.step) | 128 x 107 mm | 60 mm | 243 g | Upside down, top face on the bed | No |
| [`sector_3d_print_orientation.step`](sector_3d_print_orientation.step) | 93 x 101 mm | 24 mm | 62 g | Flat, axis vertical | No |
| [`input_drum_3d_print_orientation.step`](input_drum_3d_print_orientation.step) | 14 x 14 mm | 17 mm | 1 g | Flat, axis vertical | No |
| [`knob_3d_print_orientation.step`](knob_3d_print_orientation.step) | 26 x 26 mm | 10 mm | 6 g | Flat | No |
| [`encoder_bracket_3d_print_orientation.step`](encoder_bracket_3d_print_orientation.step) | 22 x 42 mm | 24 mm | 14 g | On its end | No |
| [`top_cap_3d_print_orientation.step`](top_cap_3d_print_orientation.step) | 24 x 68 mm | 14 mm | 23 g | Flat, as it sits | No |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 89 x 55 mm | 82 mm | 48 g | Upside down, with the arm and ear flat on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

2040 aluminium extrusion (170 mm), MGN12H rail and carriage, NEMA 17 (0.9 degree, no gearbox), T8 lead screw with a 2 mm lead and nut, 608 bearing, shaft collar, about 1 m of 1.5 mm low-creep Dyneema cord, T-nuts, M3 heat-set inserts.

## Analysis

| Reduction | Motorised travel | Per full step | Per 1/16 microstep |
|---|---|---|---|
| 14.0:1 | 0.50 mm | 0.36 µm | 0.022 µm |

Arithmetic from the model. No structural analysis has been run on this iteration.

## Notes and limits

- The base grows to 177 x 112 mm and the drive reaches about 130 mm to the right of the column.
- The sector's edge passes about 2 mm from the column's rear corner at one end of its swing.
- Assembly order: foot, motor onto the deck, deck onto the column and foot, then bearing, screw, sector, drum and cord.
- The input drum has no helical groove yet, and how the cord ends are tied off at the posts is not detailed.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Front left](pictures/front_left.jpg)<br>*Front left* | ![Front right](pictures/front_right.jpg)<br>*Front right* |
| ![Rear right](pictures/rear_right.jpg)<br>*Rear right* | ![Sector close-up](pictures/sector_close.jpg)<br>*Sector close-up* |
| ![Top](pictures/top.jpg)<br>*Top* | ![Top swing end](pictures/top_swing_end.jpg)<br>*Top swing end* |
| ![Top swing start](pictures/top_swing_start.jpg)<br>*Top swing start* |   |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
