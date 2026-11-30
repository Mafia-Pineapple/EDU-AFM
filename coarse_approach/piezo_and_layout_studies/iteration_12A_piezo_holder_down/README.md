# Iteration 12A: piezo stick-slip, holder moves down

![Preview](preview.png)

Seb's holder hangs face down from a plate on an MGN12C and is driven down towards a fixed sample by a low-voltage stick-slip drive. An AS5311 magnetic encoder reads a strip on the opposite edge, about 40 mm from the drive magnet. A constant-force spring carries about 85 % of the moving weight: a simple stick-slip model showed that without it an MGN12C stage cannot step upward at 30 V or less.

## Key points

- Moving mass about 63 g; spring about 0.52 N.
- Drive voltage aimed at 15 to 30 V (DAC plus one op-amp).
- No collisions found over 10 mm of travel.

## Pictures

| | |
|---|---|
| ![drive side](pictures/drive_side.png) | ![encoder side](pictures/encoder_side.png) |
| *drive side* | *encoder side* |
| ![side](pictures/side.png) | ![rear](pictures/rear.png) |
| *side* | *rear* |

## Status

Concept mock-up only, modelled on 30 November 2026. Bought parts (piezo stack, magnet pad, steel bar, AS5311 board, constant-force spring, NEMA 11 and gearbox, the fine scanner) are placeholder shapes and sizes, the MGN12C sizes are from the catalogue from memory, and nothing has been printed, fitted or measured. No STEP files are published until a direction is chosen to print.
