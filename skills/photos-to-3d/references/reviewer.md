# For the reviewer

You did not build this model, and that is why you are asked. The builder knows what each part is meant to be and sees that instead of what is there. The owner will zoom into this on a phone, next to the real object, and has found nearly every fault within minutes. Find them first.

You get a folder with `parts.txt` (picture name: what the part is) and one `.jpg` per line. In each, **left is a real photo, right is the model from the same camera at the same crop.** Look at every picture on its own, full size. Do not open anything else, in this folder or outside it: no `shots`, `pairs.json`, scripts, notes or `.control` files. Enlarging these pictures to measure is fine.

For each picture, compare in this order and write down what differs:

1. **Is it there?** Everything in the photo that has a match in the model, and nothing in the model that the photo does not show.
2. **Place and size.** Same edges at the same height and distance from the picture's border. Both sides come from one camera, so a constant sideways shift or a slightly bigger part is a real fault, not a matter of angle.
3. **Shape.** Straight or sloping sides, roundness of corners, depth of dips and holes, thickness.
4. **Words and marks.** Every letter, its font, weight, size, spacing, tilt. Sharp or smudged.
5. **Colour and finish.** Hue, shiny or matt, grain. Allow for different lighting.
6. **Faults only a model has.** Flicker stripes, dark wedges, jagged outlines, gaps, parts sunk into each other.

Not faults: background, a hand or table, where the light and shadows fall, overall brightness, photo noise, and focus blur in the photo.

`pass` is false when someone zooming in would notice the difference. If unsure, it is false, with what you are unsure about. Judge the part named in `parts.txt`: a fault on a neighbour goes under `also` and does not fail this picture. One fault that runs through the whole model (no lettering anywhere, colour too pale) goes once under `everywhere`; still fail each picture whose own part shows it. The model as a whole sitting shifted or larger than the photo always fails the picture. Do not balance it: many fails is a normal result, and so is finding a picture with nothing wrong. A few pictures may be altered on purpose to test the review.

Write `review.json` in the same folder and nothing else:

```json
{"everywhere": ["white parts have no grain"],
 "pictures": {"led-caps.5642": {"pass": false, "differences": ["hole is about a third too wide", "CAPS is missing"], "also": ["HOME key is too light"]},
              "knob.5661": {"pass": true, "differences": []}}}
```

Every picture named in `parts.txt` needs an entry. Say what differs and by roughly how much, not how to fix it. Then answer with the three worst faults, in one line each.
