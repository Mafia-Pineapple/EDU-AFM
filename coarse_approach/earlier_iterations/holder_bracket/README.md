# Cantilever holder bracket, first version

![Cantilever holder bracket, first version](preview.png)

*Model render. Grey and pink are printed parts; the rest are bought parts or stand-ins.*

**Superseded by the holder bracket in [iteration 8C](../../iteration_08C_solidworks_remodel/README.md).** A printed L that carries the cantilever holder face down. The upright flange bolts to the bottom of the carriage plate with four M3 screws and nuts; the level platform reaches forward with four M2 clearance holes on a 25 mm square and an 18 mm centre window. The holder's adapter plate mounts on the platform's underside. The same bracket fits every iteration.

## Parts to print

Each STEP file is already turned to its print orientation and sits on Z = 0, so import it and slice it as it is.

| File | Footprint on the bed | Height | Mass in PA6 | Orientation | Supports |
|---|---|---|---|---|---|
| [`holder_bracket_3d_print_orientation.step`](holder_bracket_3d_print_orientation.step) | 38 x 50 mm | 24 mm | 16 g | Holder face (platform underside) on the bed | No |

Masses assume solid PA6 at 1.14 g/cm³. Clearance holes include 0.2 mm for printing; M3 heat-set insert pilots are 4.0 mm.

## Bought parts

Four M3 socket cap screws and nuts, four M2 socket cap screws.

## Analysis

| Screw-head clearance (socket cap heads) | Margin |
|---|---|
| M2 head to the side rib | 0.6 mm (no washers) |
| M2 head to the flange | 5.6 mm |
| M3 head to the side rib | 2.2 mm |
| Lower M3 heads to the platform | Relieved by a pocket under each head; 3.5 mm of platform remains |

## Notes and limits

- Fit the four M3 screws and nuts before the carriage plate goes onto the rail carriage; there is only about 5 mm behind the plate afterwards.
- The M2 screws go straight down through the platform from above.
- The cantilever holder itself is not modelled.

<!-- pictures:start -->
## More pictures

Model renders from every saved view. Nothing shown has been printed or built.

|   |   |
|---|---|
| ![Above](pictures/above.jpg)<br>*Above* | ![Below](pictures/below.jpg)<br>*Below* |
<!-- pictures:end -->

## Status

Modelled only. Nothing in this folder has been printed, assembled or measured, and several bought-part sizes are assumed. Check the fits against the real parts before printing.
