# Materials, wear, light

## Starting points that matched photos

| Material | Roughness | Metal | Coat | Notes |
|---|---|---|---|---|
| Gloss paint (helmet) | .30 | 0 | .6 at .08 | Same for every paint colour |
| Matte black plastic | .5 to .65 | 0 | 0 | Needs a real grain normal map or it looks like CG |
| EPS foam | .95 | 0 | 0 | Cut its share of room light to .6. Colour about (40,39,38) |
| Soft rubber or silicone | .6 to .75 | 0 | 0 | Shape sells it: rolled edges |
| Spun metal | .44 | 1 | 0 | Anisotropic .96 plus very fine rings. Render both rotations side by side: the wrong one just looks dull |
| Cotton belt | .93 | 0 | 0 | Sheen .12 at most; .35 washed it out |
| Embroidery thread | .58 | 0 | 0 | Relief in the mesh |
| Uncoated paper jacket | .74 | 0 | 0 | Ink slightly smoother, .64 |
| Printed "carbon" | mixed | squares .92, ground .15 | .55 at .16 | It is a print of silver on slate, not woven cloth |

One part can have two finishes: the controller wheel's centre is a dark mirror inside brushed metal. Gloss does nothing without something to reflect.

## Texture from photos

- **Take the light out.** Divide by a heavy blur of brightness. Remove highlights fully; if there was a highlight because of a bevel, model the bevel. Baked-in reflections were spotted at once.
- Separate colour from print. A colour map with the ink removed can be blurred and compressed freely.
- Fill a border of clean material past every part edge, or bits of table and background bleed on. Look at texture edges before using them.
- Grain: one macro with skimming light, turned into height along the light direction, made seamless over 50 to 60 mm, tiled in millimetres.
- Tiles: loop over several widths and hide the seam by the best-matching cut. Equalise contrast so the repeat does not show.
- Where print repeats across mirrored faces, weave direction flips. Check which way it slants on each side.

## Wear

**If you can see it in a photo at that spot, include it at that strength. If not, leave it clean.** Never scatter, never tile. Scattered specks were the most "forced and obvious" thing on the controller, and they had been knowingly left in.

Find marks in the flattened photo of that exact surface, mask out print edges and grain (the first detector counted 14,658 specks, the real figure was about 1,850), and keep only those seen in two photos where possible. Cast shadows are not dirt: exclude areas crossed by a shadow edge.

## Colour matching

- Compare in Blender's Standard view. AgX greys colours and turns strong red to salmon.
- Print median RGB of the same patch in photo and render (`compare.py` does it) at the **first** render, not the last. Sample 5 or 6 spots.
- Photos differ among themselves (one belt patch ranged 20/41/68 to 70/113/171). Use a median of about 12 photos.
- Colour sampled from a shaded area is wrong. Sample from evenly lit ones.
- If you match brightness inside a comparison picture, say so, or do not do it.

## Light

A room, not a lamp: large soft window shapes in the reflections, one main direction, weak fill, warm and cool sides. Uniform grey light looks CG on any model. In the web viewer the light should stay with the viewer as the object turns, and come round underneath when it is tipped over.

"There's no light source, it makes the items look fake" was about a test page that had left out reflections. Never show the owner a version without the finished light and materials, even to test something else. They judge the look regardless of the caveat.

## Baked shading (ambient occlusion)

Worth it for depth in slots and round buttons, and the cause of five separate "smear" complaints on the camera. Rules that finally worked:
- Bake twice with normals flipped and keep the lighter value. Bake again without decals and keep the lighter.
- For round parts, average the result around each ring.
- Buried ends take the nearest visible value. Tiny marks point at one clear spot.
- Unpack on a throwaway triangulated copy and copy only the UVs back, or another island can be dropped inside a slotted face.
- Keep an `ao=0` switch in the viewer and look at every close-up with and without. If the mark disappears with it off, it is the bake.
