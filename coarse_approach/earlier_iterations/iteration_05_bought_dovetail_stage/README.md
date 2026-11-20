# Iteration 5: motorising a bought dovetail stage

![Iteration 5: motorising a bought dovetail stage](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

A different direction: buy the precision guide as a finished 40 x 40 mm dovetail Z stage and print only a motor bracket. Two stage types, each with two motor options: a rack-and-pinion stage with the motor replacing its side knob, and a feed-screw stage with the motor above it, shaft down.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`bracket_rack_nema17_geared_3d_print_orientation.step`](bracket_rack_nema17_geared_3d_print_orientation.step) | 77 x 93 mm | 48 mm | 96 g | Motor plate face down | No |
| [`bracket_rack_nema11_geared_3d_print_orientation.step`](bracket_rack_nema11_geared_3d_print_orientation.step) | 70 x 68 mm | 48 mm | 70 g | Motor plate face down | No |
| [`bracket_screw_nema11_3d_print_orientation.step`](bracket_screw_nema11_3d_print_orientation.step) | 116 x 94 mm | 50 mm | 125 g | On its side | No |
| [`bracket_screw_nema17_3d_print_orientation.step`](bracket_screw_nema17_3d_print_orientation.step) | 120 x 101 mm | 58 mm | 152 g | On its side | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

A 40 x 40 mm dovetail Z stage (rack-and-pinion or 0.5 mm pitch feed-screw type), a NEMA 17 or NEMA 11 motor (with a 100:1 gearbox for the rack stage), shaft coupler.

## Analysis

| Stage | Motor | Travel per full step | Per 1/16 microstep |
|---|---|---|---|
| rack-and-pinion Z stage (LWZ4040 type) | NEMA 17 + 100:1 gearbox | 1.00 µm | 0.062 µm |
| rack-and-pinion Z stage (LWZ4040 type) | NEMA 11 + 100:1 gearbox | 1.00 µm | 0.062 µm |
| feed-screw Z stage (MC4E-40 type) | NEMA 11, direct | 2.50 µm | 0.156 µm |
| feed-screw Z stage (MC4E-40 type) | NEMA 17, direct | 2.50 µm | 0.156 µm |

Nominal figures for a 200-step motor. Backlash is not included.

## Notes and limits

- **The brackets are sized to placeholder stages.** No CAD model of either stage was found, so the stage dimensions are estimates from listing photos and similar catalogue stages. Measure the real stage before printing a bracket.
- The feed-screw stage suits a motor better, since its fine pitch needs no gearbox.
- The rack stage's travel per knob turn (about 20 mm) is taken from a comparable stage, not the listed one.
- NEMA 11 dimensions are typical 28 mm frame values and were not checked against a motor.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Rack-and-pinion stage, NEMA 11 geared front](pictures/rack_nema11_geared_front.jpg)<br>*Rack-and-pinion stage, NEMA 11 geared front* | ![Rack-and-pinion stage, NEMA 11 geared rear](pictures/rack_nema11_geared_rear.jpg)<br>*Rack-and-pinion stage, NEMA 11 geared rear* |
| ![Rack-and-pinion stage, NEMA 17 geared front](pictures/rack_nema17_geared_front.jpg)<br>*Rack-and-pinion stage, NEMA 17 geared front* | ![Rack-and-pinion stage, NEMA 17 geared rear](pictures/rack_nema17_geared_rear.jpg)<br>*Rack-and-pinion stage, NEMA 17 geared rear* |
| ![Screw-driven stage, NEMA 11 front](pictures/screw_nema11_front.jpg)<br>*Screw-driven stage, NEMA 11 front* | ![Screw-driven stage, NEMA 11 rear](pictures/screw_nema11_rear.jpg)<br>*Screw-driven stage, NEMA 11 rear* |
| ![Screw-driven stage, NEMA 17 front](pictures/screw_nema17_front.jpg)<br>*Screw-driven stage, NEMA 17 front* | ![Screw-driven stage, NEMA 17 rear](pictures/screw_nema17_rear.jpg)<br>*Screw-driven stage, NEMA 17 rear* |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
