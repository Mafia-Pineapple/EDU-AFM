# Jog dial for the coarse approach Control page

## Intent

The Control page is modelled on Bambu Studio's device page. The jog controls should look like its round jog pad
instead of a grid of buttons, and the right column should not leave empty space under the Target card.

## Approaches considered

1. **Round dial (chosen).** A wheel split into a top half (toward the top end) and a bottom half (toward the
   bottom end). Each half has four concentric bands, the smallest step nearest the centre and the largest on
   the rim. Home is the hub. "To top" and "To bottom" sit in a narrow column beside the dial, where Bambu puts
   its Bed buttons. John sketched the same thing and picked this one.
2. **Bed-style column.** A vertical stack of buttons like Bambu's Bed control. Honest for one axis, but it
   looks close to the old grid.
3. **Copy Bambu's wheel directly.** Ruled out: that wheel is two axes with two step sizes; this stage is one
   axis with four.

## Design

- `JogDial` in `ui/widgets.py` paints the whole dial and does its own hit-testing. Each region is a small
  object that answers like a button (`click`, `setEnabled`, `setText`, `setToolTip`), so the page code and the
  tests treat regions as buttons.
- Band labels are the signed distance in nominal mm, taken from the mechanism's jog steps, so they still
  follow Settings.
- Unchanged: the travel bar, disabling jogs toward an active limit switch, tooltips with native units, Home
  hidden for mechanisms that cannot home.
- The jog card takes the spare height in the right column, so the Target card sits at the bottom and the dial
  grows with the window (up to a cap).

## Not included

Keyboard focus on individual bands. The old buttons could be tabbed to; the dial is mouse-only for now.
