# Measuring and modelling

Contents: how to measure · build rules · hard-surface gadget · control panel · smooth shell · mechanism · cloth · keyboard and repeats · book and boxes · what was never photographed

## How to measure

| Want | Do |
|---|---|
| Position on a face | `flat.py` at that face's exact height, `--grid`, read it off. Sharpness itself tells you the height is right. Anything above the plane is displaced, so make one map per height |
| Height or depth | Same spot in 3 to 6 photos from different angles, `points.py`. Do not trust "sweep the height until photos agree": it locks onto print behind the part, and had knobs 2.3 mm too tall |
| A straight edge | Click it once in each of 3 to 8 photos, solve line position and height by least squares, print the miss per photo: `lines.py`. Photos from one height only cannot give the edge's height, and it says so |
| A simple body | One parametric box fitted to all clicked edges together, sizes and slopes as the unknowns |
| Side profile of a button | Low-angle photos of every copy of it, outlines laid over each other |
| Round part cross-section | Draw circles at (radius, height) through many photos and adjust |
| Number of ridges | Unwrap to polar or cylinder, FFT over the **full** turn, several photos. Guesses said 14 to 18, partial traces 10.5, truth 12 |
| Thickness | Draw the model outline at two or three candidate values over photos and look |

- Click features on the **original** photo, never on a texture that was already straightened: re-warping a warped picture put camera buttons up to 5 mm off.
- One flat mapping cannot serve a face with several depths. Give each part its own depth.
- Two identical-looking halves are not exact copies. Measure both.
- One small offset between two photo groups can hide: try shifting one group in steps and watch for the match count to jump.

## Build rules

- One parameter block at the top, one script, rebuild from nothing in seconds. Do not stack patch scripts that edit an older build; order bugs crept in and old patches could not be rerun.
- **One exact boolean with all cutters**, not a chain. Nudge cutters off shared planes (.0005 of the size). `bkit.boolean` asserts that something changed: a camera deck and an engraved groove both vanished silently before there were asserts.
- Remove doubled points from outlines before insetting (`dedupe`), or shells disappear.
- Real moulded corners are squarer than arcs: `rrect(..., p=2.4)` or a superellipse (keycaps: 4.3).
- No two surfaces at the same height. Offset by at least .0005 of the size or join them. They flicker on screen, and worse when the viewer's near distance is tiny.
- Fewer segments beats simplifying later. 144 around a lens body was plenty. 700k of the camera's triangles were hidden in grooves nobody sees.
- Give each separate patch an outward direction and flip it if wrong (`outward`). Inside-out faces look like dark stains or a woven pattern, and get blamed on materials.
- Hidden geometry causes trouble (dark rings when shading is baked, wasted size). Cut it away.
- Check each part against its housing: a switch too small for its slot reads as wrong at once.
- Keep moving parts as separate named objects with their own origins.

## Hard-surface gadget (camera)

Find the body frame from its flat faces, flatten each face, trace the outline from straight above (it was bowed, not a rounded rectangle). Lathe everything round. Leather is a small seamless patch, real relief and a border of its own, not a stretched photo. Engraved logos are cut in with sloped walls. Measure a sub-assembly (dial with switch lever) from at least four photos before modelling it: an invented flat plate under it stuck out past the edge.

## Control panel (DJ controller)

1. Reference: one sharp full top photo, four corners, published size.
2. Mask out raised parts before matching other photos to that plane, or knob tops drag the solve.
3. One map per height: panel, buttons, wheels, knobs.
4. `layout.py`: a plain table of every control with position, size, type. Auto-fit where lines are clean, read the rest by eye off the grid.
5. One body, all openings in one boolean, materials by position, coordinates in mm so print cannot stretch.
6. Soft rubber: wide base, sides leaning in, rolled edge, sitting in a shallow sloped dip. Not a peg in a hole.

## Smooth shell with openings (helmet)

- Trace in a view from straight above where distance from the centre is the angle from the crown. A latitude/longitude unwrap is fine for storing heights and hopeless for drawing. In the top view a straight 3D edge is an arc: draw it as a great circle (interpolate the two end directions on the sphere), not a straight line.
- First find the mirror plane properly, including roll. Yaw alone gave 59% mirror overlap, with roll 84%. Trace one half, mirror the **shape**, never the markings: a logo on one side got copied to the other.
- Trace as points with a "sharp corner" flag, smooth curves between. **Draw the trace over the colour view and look before making any 3D.**
- Heights: smooth the scan radii heavily, using only points well away from edges. Heavy smoothing is right once outlines are exact; light smoothing ripples.
- Flat-faceted regions melt under any smoothing. List their corners and fold lines by hand and fit planes between them. A flat plane is linear in 1/radius, which makes the fit simple. Make every fold a real mesh edge and take normals from the surface formula, not the triangles.
- Edges get a small rounded lip and a painted skirt before the wall. Holes need walls and something behind them. Openings you can see straight through look paper-thin.
- Do not fix scan edges. Darkness, depth, tint and thickness were all tried as "is this a hole?" tests, and every one cut good parts away.
- If white and grey differ only in colour, it is paint. Do not invent a recess or metal for it.

## Mechanism (helmet dial)

"Do you know what it is physically?" is the right question. From close-ups, write two sentences on how it works (straps slide through the housing in opposite directions, the knob winds them, wedges lock into the arms). Measure the parts on the scan in gridded straight-on views. Then put every part on one measured curve, stacked by layer. The knob gets its own axis and is geometry throughout. Slot joints into each other: a hairline gap shows as a black line, an overlap at the same thickness as a zigzag.

## Cloth and straps (belt)

The scan is only the jig. Model a strip, with coordinate `s` along and `v` across.

1. **Work out the layering first** from evidence, not from one photo: stitch rows run along the strap, the twill's slant tells you which face is showing, a fold mirrors direction, shadows show who is on top. How such a thing is normally tied is legitimate evidence. Name every visible piece, then write one ordered path from tip to tip.
2. Trace stations: visible (both edges clicked, and how much of the width is really seen), hidden (guessed depth, no weight), fold lines. Check that widths come out constant and total length is believable.
3. Relax: coarse grid first with contacts slightly **thicker** than the real cloth, more iterations each round, then refine with the knot pinned. Starting fine collapses it. Smoothing shrinks loops, so print the length after each stage.
4. **Prove the order**: shoot rays through the knot and list strands front to back, and render from behind. A wrong hidden strand looks right from the front, and once strands pass through each other the solver never undoes it.
5. Fix late local faults locally. Re-editing the path for one corner broke the hidden order.

Fabric is three layers: a full-width tile of real cloth with the lighting removed, a non-repeating map of puckers over the whole length, and separate detailed sheets for the special ends. Embroidery is low relief in the mesh plus thread detail in the normal map. The back of embroidery is its own messy pattern: use its own photo.

## Keyboard and other repeats

Use the known pitch as the ruler. Average the outline over all copies of a part for one clean shape, share meshes, but keep each copy its own object. Use one size per class of legend. Test one part in its moved position: print projected from above must stay with the key.

## Books and boxes

Make coordinates real millimetres along the unfolded jacket, so print wraps the spine without stretching. Boards bow a few mm. Cut edges of the paper have their own colour. Regenerate barcodes from the number and check against the photo; never trace them.

## What was never photographed

Use the symmetrical side, the same material from elsewhere on the object, or leave it plain. Never invent a feature. Keep a list as you go and give it to the owner at the end.
