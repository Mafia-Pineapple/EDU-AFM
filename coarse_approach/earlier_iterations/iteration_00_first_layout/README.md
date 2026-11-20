# Iteration 0: first layout

![Iteration 0: first layout](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

The first sketch of the stage: an L-shaped printed frame with the rail on the upright, the geared motor on a shelf at the top, and the lead screw in front of the carriage. It established the layout and the collision checks. It was not designed for printing and is kept for the record.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`frame_3d_print_orientation.step`](frame_3d_print_orientation.step) | 206 x 116 mm | 75 mm | 192 g | On its side, one side face on the bed | Likely, under the upper edge gusset |
| [`carriage_plate_3d_print_orientation.step`](carriage_plate_3d_print_orientation.step) | 82 x 33 mm | 54 mm | 33 g | On its side, one side face on the bed | Possibly, under the nut tab |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

MGN12H rail (100 mm) and carriage, NEMA 17 with 100:1 planetary gearbox, T8 lead screw and nut, shaft coupler.

## Notes and limits

- Superseded by iteration 1, which has the same layout redrawn as a constant cross-section.
- The edge gussets make it awkward to print without supports.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Preview](pictures/preview.jpg)<br>*Preview* |   |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
