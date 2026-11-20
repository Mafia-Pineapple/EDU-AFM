# Iteration 8C: SolidWorks remodel of the build candidate

![Iteration 8C assembly in SolidWorks](preview.png)

*The assembly as modelled in SolidWorks, with fasteners and the indicator in place.*

Iteration 8 rebuilt by hand in SolidWorks as native, feature-based parts, with the fastener hardware
modelled and the assembly fully mated. It keeps iteration 8's layout: a 2040 aluminium extrusion column
carrying an MGN12 rail, the geared stepper beside the column driving a lead screw through a coupler, and a
carriage plate whose side arm carries the nut. The cantilever holder bracket hangs from the bottom of the
carriage plate.

## What changed from iteration 8

- **Foot:** a 100 x 100 mm base with a grid of counterbored M6 holes, so it can be placed anywhere on a 25 mm
  breadboard, and a taller collar (70 mm overall) with ribs made as rib features.
- **Motor mount:** the three-walled motor cradle is replaced by a compact bracket (`nema_mount`) that bolts to
  the column's slots and takes the gearbox's four M3 screws on its shelf.
- **Carriage plate:** remodelled with a rounded nut arm and a gusset under it.
- **Holder bracket:** remodelled as a 40 x 40 x 40 mm part with counterbored M2 and M3 holes.
- **Column:** 175 mm of 2040 extrusion (iteration 8 used 170 mm).
- **Drive hardware:** an 8 mm to 8 mm jaw coupler (25 mm diameter, 30 mm long) and a T8 lead screw with a
  spring-loaded anti-backlash nut.
- **Fasteners:** socket head cap screws, washers and T-nuts are placed in the assembly.
- **Top cap:** carried over unchanged from iteration 8 as an imported body.
- **Not included:** the encoder bracket and the bus-servo variant from iteration 8.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports expected | Model state |
|---|---|---|---|---|---|---|
| [`foot_3d_print_orientation.step`](foot_3d_print_orientation.step) | 100 x 100 mm | 70 mm | 163 g | Upright, base on the bed | No | 4 of 4 sketches fully defined |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 75 x 55 mm | 90 mm | 37 g | Upside down, nut arm flat on the bed | No | 6 of 6 sketches fully defined |
| [`holder_bracket_3d_print_orientation.step`](holder_bracket_3d_print_orientation.step) | 40 x 40 mm | 40 mm | 19 g | Face with the 22 mm window on the bed | No | 4 of 4 sketches fully defined |
| [`nema_mount_3d_print_orientation.step`](nema_mount_3d_print_orientation.step) | 45 x 48 mm | 36 mm | 20 g | Shelf face with the 22 mm gearbox hole on the bed | No | 4 of 4 sketches fully defined |
| [`top_cap_3d_print_orientation.step`](top_cap_3d_print_orientation.step) | 24 x 68 mm | 14 mm | 23 g | Flat, as it sits | No | imported body, no sketches |

Masses assume solid PA6 at 1.14 g/cm3. The print orientations were chosen from the exported shapes and have
not been sliced; check overhangs in the slicer before printing.

## Assembly as modelled

| | |
|---|---|
| Components | 60 |
| Mates | 137 |
| Mate status | every component fully defined |
| Socket head cap screws | 26 |
| Washers | 8 |
| M5 T-nuts | 10 |
| M3 T-nuts | 4 |

## Bought parts

2040 aluminium extrusion (175 mm, end bores tapped M5), MGN12 rail and MGN12H carriage, NEMA 17 stepper with
100:1 planetary gearbox, 8 mm to 8 mm jaw coupler, T8 lead screw with anti-backlash nut, M3 and M5 T-nuts for
20-series extrusion, socket head cap screws and washers, M3 heat-set inserts. For bench tests: a digital
indicator with an 8 mm stem.

## Notes and limits

- The four remodelled parts are dimensioned directly; they do not use global variables or equations.
- This iteration has not been through the stiffness analysis or the script collision checks used for
  iterations 1 to 8, so the figures in the iteration 8 folder do not carry over to it.
- Screw-head clearance and driver access have not been reviewed part by part.
- The bought-part models used in the assembly are community models with unverified dimensions. The gearbox
  pattern (four M3 on a 28 mm circle), the rail and carriage, the coupler and the lead screw nut all need
  checking against the parts actually bought.
- The rail's length and height on the column were carried over from iteration 8; travel is still about 10 mm.
- Native SolidWorks files, the bought-part models and renders are kept in the project's working folder, not
  in this repository.

<!-- pictures:start -->
## More pictures

SolidWorks views of the assembly and its printed parts. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Assembly back](pictures/assembly_back.jpg)<br>*Assembly back* | ![Assembly dimetric](pictures/assembly_dimetric.jpg)<br>*Assembly dimetric* |
| ![Assembly front](pictures/assembly_front.jpg)<br>*Assembly front* | ![Assembly isometric](pictures/assembly_isometric.jpg)<br>*Assembly isometric* |
| ![Assembly left](pictures/assembly_left.jpg)<br>*Assembly left* | ![Assembly right](pictures/assembly_right.jpg)<br>*Assembly right* |
| ![Assembly top](pictures/assembly_top.jpg)<br>*Assembly top* | ![Assembly trimetric](pictures/assembly_trimetric.jpg)<br>*Assembly trimetric* |
| ![Carriage plate dimetric](pictures/carriage_plate_dimetric.jpg)<br>*Carriage plate dimetric* | ![Carriage plate isometric](pictures/carriage_plate_isometric.jpg)<br>*Carriage plate isometric* |
| ![Foot dimetric](pictures/foot_dimetric.jpg)<br>*Foot dimetric* | ![Foot isometric](pictures/foot_isometric.jpg)<br>*Foot isometric* |
| ![Holder bracket dimetric](pictures/holder_bracket_dimetric.jpg)<br>*Holder bracket dimetric* | ![Holder bracket isometric](pictures/holder_bracket_isometric.jpg)<br>*Holder bracket isometric* |
| ![Nema mount dimetric](pictures/nema_mount_dimetric.jpg)<br>*Nema mount dimetric* | ![Nema mount isometric](pictures/nema_mount_isometric.jpg)<br>*Nema mount isometric* |
| ![Topcap dimetric](pictures/topcap_dimetric.jpg)<br>*Topcap dimetric* | ![Topcap isometric](pictures/topcap_isometric.jpg)<br>*Topcap isometric* |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes
are assumed. Check the fits against the real parts before printing.
