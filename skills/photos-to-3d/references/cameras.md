# Cameras: scan, solve, and prove it

Contents: masks · scanning · when the scan is wrong · focal length · tightening · proving poses · placing leftover photos · two sets that will not merge · without a Mac

## Masks

`bin/mask` (Apple Vision) did 127 photos in 16 s and was excellent on objects standing on something. Look at the contact sheet from `cut.py` anyway. It fails on frame-filling close-ups (no mask) and picks whole people when the object is worn.

- **Worn or soft object:** mask by its colour instead (HSV range, open 5, close 9, keep the big piece near the centre), then `cut.py --ring 90` to keep some of the shirt. Plain cloth has nothing to track, and the loose cut placed 81 of 98 photos against 71 for the tight one. The body goes away later because only the traced object is modelled.
- **Held in a hand:** `--skin`.
- Never crop the pictures and always keep their EXIF: the lens geometry depends on both.

## Scanning

Quick scan first (`2016 px`, `reduced`, `normal`): about a minute. Only go to 4000 px / `full` (3 to 5 minutes) when the quick one is whole and you need finer heights or colour to trace on. Bigger is not better for placement: the belt placed 81 photos at 2600 px and 72 at 4032. `high` sensitivity helps dark plain insides, and is slower. Results vary a little between runs.

## When the scan is wrong

Run `views.py`. Known faces of failure:

| You see | Cause | Do |
|---|---|---|
| A flat slab, every photo placed | The floor was modelled; it had more features than the object | Masks missing or not used |
| Two half-objects joined at an odd angle | The object was moved or flipped, or one group (often the straight-down shots) links to nothing | Scan with groups left out: `scan cut b reduced normal 5160,5161,...`, run two or three groupings one after another. Or scan each set alone and join them (below) |
| `cams_from_scan` warns that focal is far from EXIF | Same thing: the fused scan is bigger than the masks | Same |
| Half the object missing | Photos of that side not placed | See "placing leftover photos" |
| Soft, melted edges | Normal. No setting fixes it | Move on, build by hand |

The camera photos behave like this every time; it took leaving out nine straight-down shots and scanning at full size to get one usable body. If one side is good, you can also keep only its photos and place the rest by flat maps.

## Focal length

Start from EXIF: `f_px = f35 / 43.267 x diagonal_px`. True values sat within 6% of it (ultrawide macro about 0.95, main lens about 1.04 because of close focus). **A solve that wants more than 8% is wrong even at 0.3 px error.** A flat object seen only from above fits any zoom equally well: one solve reached 0.30 px with a focal 1.75 times too long. Hold zoom to EXIF, add tilted photos (30 to 60 degrees), and only then let it move.

Solve each lens separately. The phone switches to its ultrawide for close-ups.

## Tightening

`cams_from_scan.py` renders the scan from each camera and lines it up with the photo by optical flow. Expect 2 to 6 px at full size, good enough for shape and layout. It matches to a soft surface, so for lettering or tiny parts go further:

- **Round parts** (lens, dial, wheel): fit exact circles through many photos at once. Took a lens from 4.9 to 1.3 px. One unknown circle (centre, axis, radius), edge points sampled along each photo's visible rim, distance to the projected circle as the error, solved together with the poses.
- **Flat faces:** match photos to a flattened map of that face. `pose_flat.py` then `refine.py`, with a small search radius so the neighbouring identical knob cannot be picked.
- **Everything jointly** (bundle adjustment): `refine.py` does this for anything with a printed or patterned flat face. On the keyboard: 32 photos, 5 s, 0.4 px, 0.2 mm from the cameras of the finished build. For other matched points copy its `solve()`: poses, lens and points as unknowns, a sparse Jacobian pattern, soft_l1 loss.
- **A small area you are about to measure:** re-solve just those two or three photos against points near it. One "good" photo was 12 px off at a dial and came down to 1.1 px. Another stayed bad and was dropped.
- **A photo you will overlay or wipe:** render the finished model, match render to photo, solve again. One that looked superb as a thumbnail was 18.6 px off.

## Low-angle and close-up photos

- `pose_flat.py` fails on most of them: print seen at a slant no longer looks like the map. Read 6 to 12 spots by eye in each (`crop.py --photo`), spread wide, and give them to `refine.py`. Clicks 10 to 15 px off are fine, it finds the exact places itself.
- Rows of the same thing: always pass `--tiles` and keep `--search` under half the gap, so a patch cannot slide onto its neighbour.
- **One zoom and one distortion per lens**, never per photo. Solved per photo with a tight limit, 23 of 34 keyboard photos sat on the limit. Adding distortion took the miss from 1.4 to 0.5 px.
- **Ultrawide close-ups can have their lens centre off by 100 to 270 px**, most likely from stabilisation. The sign is a photo that stays at 2 to 5 px while others are at 0.5. `--centre 5642` took the worst unused spot from 62 to 9 px. It can also make a photo worse, so judge it only on spots the solve did not use.

## Proving poses

1. `audit.py` on every photo, then `--big` for the ones you will rely on. Low overlap can simply be a bad mask: look before dropping. Outline and inner edges should both sit on the photo.
2. `shiftcheck.py` whenever something repeats. Needs marks that differ (light and dark keys, print and blank).
3. Mark a point in two photos, project it into four others with `crop.py`.
4. Spots the solve never used, out at the corners, in `proof.json` for `gate.py cameras`. A middle error of 4.8 px hid a 61 px one at the near corner, and side-by-side pictures did not show it.
5. Red flags: error of exactly 0.0 (matches collapsed onto one spot), all matches in one corner, camera behind the surface, focal far from EXIF, fewer than about 20 matches.

How many "placed" photos were really wrong: camera 6 of 107, controller 2 of 71, keyboard 9 of 74, belt 0 of 81.

## Placing leftover photos

Close-ups of backs and undersides rarely join the main scan, and they are often the best detail photos.

- Flatten the face from a placed photo, match the leftovers to that flat map. Recovered 20 controller photos in 8 s. Each new one can serve as a reference for the next.
- Few features: match each printed word near where it should be, then solve from word corners. Repeated words cause wrong locks, so vote across words.
- Last resort: read 8 to 14 points by eye and solve. Fine for looking, not for measuring.
- Brute-force matching against rendered views of a dark scan failed completely.

## Two sets that will not merge

Scan each alone, then align the two meshes in code: many starting rotations, closest-point steps on points sampled from both, keep the best few and refine.

- Free scale is a trap: it shrank one mesh to nothing with the best score of all. Fix the scale, sweep it in 2% steps.
- Choose by **how many points agree**, not by lowest error. A dome fits many ways.
- Confirm with a two-colour overlay, and by comparing where both sets see the same surface.

## Without a Mac

`mask` and `scan` are Apple-only. Substitutes that give the same two things (masks as `masks/<name>.png`, and poses): rembg or SAM for masks, COLMAP for poses. Convert COLMAP's cameras straight into `cams.json` (same axes: x right, y down, z forward). Not tested in the six builds. The flat route needs neither.
