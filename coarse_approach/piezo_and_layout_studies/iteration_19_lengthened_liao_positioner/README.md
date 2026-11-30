# Iteration 19: Liao's nanopositioner with a lengthened Z

![Preview](preview.png)

The open-source XYZ nanopositioner of Liao et al. (HardwareX 11, 2022), kept as published, with only its vertical unit made longer: about 10 mm of Z travel instead of 6. The sample rides on the positioner and moves up to Seb's cantilever holder, which hangs face down from a fixed printed bridge, so the tip stays still. An AS5311 magnetic encoder sits beside the Z unit to read its height.

## What changed from Liao's design

- **X and Y units:** unchanged, using Liao's own geometry.
- **Z unit:** Liao's three V-Nano parts are lengthened by cutting each one where its cross-section is constant and inserting extra length. Every feature above the cut keeps its shape and moves up.
  - **V-Nano-01 (base block):** 14 mm longer, so the unit is 28 mm tall instead of 14.
  - **V-Nano-02 (platform):** its post is longer, and the post's two holes are now 10 mm apart to suit the longer slide.
  - **V-Nano-03 (cover):** 14 mm longer.
- **Slide:** NB SYBS 6-21 in place of the 6-13. It has the same cross-section, 21 mm length and 12 mm of stroke; 10 mm is used, leaving 1 mm spare at each end.
- **Drive:** Liao's own piezo stack and two 3 mm magnets on the slide table's side wall. The stack stands on a new pedestal so the magnets stay on the table over the longer travel.
- **Encoder:** an AS5311 board on the Z unit's outside face, on the side without Liao's connector. Its magnetic strip hangs from a small printed arm on the platform. It rides on X/Y with the Z unit, so it reads Z only.

## Key points

- **Moving mass about 6 g** (platform, slide table, sample puck, encoder arm and strip). That is light enough that Liao's stack, in a simple stick-slip model, steps up and down almost evenly from 30 V without a spring.
- **Travel:** at the bottom of travel the platform clears the block by 0.5 mm. At the top, the sample reaches 0.3 mm past the tip.
- **Checked in the model:** no collisions at the bottom, middle and top of travel. The magnets stay on the slide table and the encoder stays over its strip for the full 10 mm.
- **Assembly order follows Liao's:**
  1. Screw V-Nano-01 to the X/Y units before the platform goes on.
  2. Screw the post to the slide table before the cover goes on.
  3. Fit Seb's holder from above through the bridge's open frame.

## Pictures

| | |
|---|---|
| ![front left](pictures/front_left.png) | ![front right](pictures/front_right.png) |
| *front left* | *front right* |
| ![Z unit, cover off](pictures/z_unit_cutaway.png) | ![encoder](pictures/encoder_closeup.png) |
| *Z unit, cover off* | *encoder beside the Z unit* |
| ![bottom of travel](pictures/z_unit_bottom_of_travel.png) | ![top of travel](pictures/z_unit_top_of_travel.png) |
| *bottom of travel* | *top of travel* |
| ![tip over the sample](pictures/tip_closeup_top_of_travel.png) | ![side](pictures/side.png) |
| *tip over the sample, top of travel* | *side* |

## Status

This is a concept model, made on 30 November and 1 December 2026, and nothing has been printed, machined, fitted or measured.

- The SYBS 6-21 slide, sample puck, AS5311 board and cantilever holder are placeholder shapes.
- The slide's widths and hole pitches are read from the NB catalogue and must be checked against a real part.
- The frame screw pattern under Liao's X unit is a guess.

No STEP files are published until a direction is chosen to build.

## Credit and licence

The X/Y units and the V-Nano parts this iteration is built from are by Hsien-Shun Liao, En-Te Hwu and co-authors: "Low-cost, open-source XYZ nanopositioner for high-precision analytical applications", HardwareX 11 (2022) e00317. Their design files are at https://doi.org/10.17605/osf.io/7fk3u under CC BY-SA 4.0. The lengthened parts shown here are a derivative of that design and are shared under the same licence.
