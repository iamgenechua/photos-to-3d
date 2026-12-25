# Checking

The owner found nearly every fault within minutes, on a phone, by zooming in. Each time a check had passed. So this list has two halves.

## Checks that caught real errors

- **Tight crops, photo beside model, same solved camera** (`compare.py --at`). Every label, every part, both sides, underside, inside.
- **The finished web page through the photo's camera** (`shot.mjs 'cam=...'`), as export changes things.
- **A photo kept out of all tuning**, used only at the end.
- **Outline and inner edges drawn over photos** (`audit.py` with your own model).
- **Drawing a trace over the source before building 3D from it.**
- **A point marked in two photos, projected into four more.**
- **Printing numbers against a known size** you did not use.
- **Asserts in the build** for every boolean, and counts of parts.
- **Low-angle views** of flat rings and silhouettes, for shading wedges and rough edges.
- **Behind and from below**, for order of layers and forgotten sides.
- **Shading on/off, light/full, one/many lamps**: separates causes in one sheet.
- **Diagnostic colours** (walls red, liner blue) when you cannot tell what you are looking at.
- **Moving states**: key pressed, page loading, light sweeping. Bugs hid there because every check looked at the end state.

## Why a separate reviewer

The builder knows what a part is meant to be and sees that. The first time a fresh agent got 16 pairs of a rough keyboard it listed the missing knurling, a seam the photo did not clearly show, edges too sharp, and measured how far both altered pictures had been moved almost exactly. Its picture of a part is only as good as `parts.json`: it cannot miss a label you never listed, so read the photos once more for unlisted things before each review. It cannot judge what no photo shows, and it does not replace the owner.

## Checks that lied

| Check | Why it lied |
|---|---|
| Full-frame side by side | Hides type, edges, profiles. "Reads as the same camera" was taken back after zooming |
| "All photos placed", sub-pixel error | See `cameras.md` |
| Lowest error wins | Collapsed answers score best. Count agreement as well |
| Comparing with your own earlier version | Both had the fault. Only the photo is the truth |
| Contact-sheet thumbnails | One "superb" pose was 18.6 px off |
| Old pictures | A step failed and last time's image was reviewed. Delete outputs before rendering; `compare.py` prints their age |
| Exit code after `;`, `\| tail`, `\| grep`, `\|\| true` | Hid a crashed build, so the page was repacked with old parts and looked "unchanged" |
| A mask that says 1.0 everywhere, a printed "ok" that is hard-coded | They cannot fail. Make sure a check can say no |
| Checking, then changing the shape once more | The final belt was never re-compared. Rerun the comparison last |
| Your own "closest so far" | Look at one zoomed photo beside one zoomed render before writing any more clean-up code |

## If it looks wrong and you do not know why

1. Put photo, model and the intermediate (mask, map, normal) side by side at the same spot. Do this before the second guess, not the fourth.
2. Query the thing itself: which object is at this pixel, which UV, which triangle.
3. If changing a setting changes nothing, the setting is not connected.
4. If two rounds of repair only change the kind of wrong, the method is wrong. That was the helmet: three hours of cleaning edges that were never in the data.

## Before showing

- Went through the inventory line by line at close zoom.
- Every feature has a photo, or is on the list of guesses.
- The last comparison was made after the last change.
- Looked at it at phone size, and at the closest zoom allowed.
- Known fakery removed. If you would list it as a gap, fix it or leave it out.
