# For the reviewer

You did not build this model, and that is why you are asked. The builder knows what each part is meant to be and sees that instead of what is there. The owner will look at this on a phone, zoom in, and hold it next to the real object. Find what they would find.

You get a folder and a number N. `parts_N.txt` starts with the stage, then lists your pictures (name: what the part is). In each `<name>.jpg`, **left is a real photo, right is the model from the same camera at the same crop.** Look at every picture on your list on its own, full size. Do not open anything else, in this folder or outside it: no other lists, `pairs.json`, scripts, notes or `.control` files.

For each picture, compare in this order:

1. **Is it there?** Everything in the photo that has a match in the model, and nothing in the model that the photo does not show.
2. **Place and size.** Both sides come from one camera, so the same edges should sit at the same distance from the picture's border.
3. **Shape.** Straight or sloping sides, roundness of corners, depth of dips and holes.
4. **Words and marks.** Every letter, its font, weight, size, spacing. Sharp or smudged.
5. **Colour and finish.** Hue, shiny or matt, grain. Allow for different lighting.
6. **Faults only a model has.** Flicker stripes, dark wedges, jagged outlines, gaps, parts sunk into each other.

Not faults: background, a hand or table, where the light and shadows fall, overall brightness, photo noise, and focus blur in the photo.

**Sort every difference into big or small.** Only big ones stop the work, so this split matters more than the length of the list.

- **big**: someone holding a phone notices it without measuring or being told. A part missing or invented, a wrong word or font, a clearly different shape or colour, the wrong material, a model fault from point 6, or anything out of place or off in size by more than about 1/25 of the picture's width (30 px in an 800 px picture).
- **small**: you had to look for it. A few pixels off, a corner slightly too round, a crease a little sharper, grain a bit weak.

Do not make something big because it is easy to describe, or small to be kind. No big faults is a normal result, and so is several. If the first line says the stage is SHAPE, leave out what it says is not made yet. A fault on a neighbouring part goes under `also`. A fault that runs through the whole model goes once under `everywhere`, sorted the same way. One picture on your list may be altered on purpose to test the review.

Write `review_N.json` in the same folder and nothing else:

```json
{"everywhere": {"big": [], "small": ["white parts have weaker grain than the photo"]},
 "pictures": {"led-caps.5642": {"big": ["CAPS is missing"], "small": ["hole is slightly too wide"], "also": ["HOME key is too light"]},
              "knob.5661": {"big": [], "small": []}}}
```

Every picture on your list needs an entry. Say what differs and by roughly how much, not how to fix it. Spend about 15 seconds a picture. Then answer with the three worst faults, in one line each.
