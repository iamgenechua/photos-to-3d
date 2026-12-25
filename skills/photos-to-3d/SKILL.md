---
name: photos-to-3d
description: Turn a set of phone photos of a real object into a faithful 3D model in Blender, plus a small web/phone-ready GLB and viewer page. Covers photo intake, masking, photogrammetry, camera solving, measuring from photos, hand-building the part geometry, lettering and logos, materials, wear, checking against the photos, and shrinking for the web. Use this whenever someone has pictures of a physical thing (gadget, instrument, helmet, clothing, keyboard, book, tool, toy, product) and wants it modelled, scanned, recreated, "made in 3D", put on a website as a spinnable object, or rendered realistically, even if they do not mention Blender or photogrammetry. Also use it to fix a scan that came out melted, wobbly or smeared, and for a making-of film or turntable of such a model.
---

# Photos to 3D

Learned from six real builds: a camera, a DJ controller, a bike helmet, a jiu-jitsu belt, a keyboard and a book. The owner judged each one on a phone, zoomed in, next to the real thing.

## The idea that makes it work

**The photos are the truth, the scan is a ruler, and the model is built by hand from measurements.**

Photogrammetry on phone photos gives good camera positions, scale and rough heights. Its surface is always soft: edges melt, black and shiny parts smear, print blurs. Every attempt to clean up a scan surface failed. The helmet took about 3 hours of clean-up that was thrown away; tracing the same vents by hand looked right in 10 minutes. So use the scan to find out where the cameras stood and how big things are, then build crisp parts with numbers and check them through the photos' own cameras.

## Set up

```bash
S=<this skill>/scripts; $S/setup.sh                 # once per machine, about 15 s, needs Blender installed
PY=~/.cache/photos-to-3d/venv/bin/python; T=~/.cache/photos-to-3d
mkdir -p ~/scans/<object> && cd ~/scans/<object>     # one folder per object, outside any website repo. Run everything from here
```

**One pipeline, with a stop after each stage.** The stages pass files to each other, and `gate.py` decides whether a stage may be left by looking at evidence on disk and its age. Change the model or cameras after a check and that check fails again. This exists because nearly every fault in the six builds got through a check that the builder did, read kindly, or did before one last change.

| Stage | Steps | Leave it with |
|---|---|---|
| Cameras | 1 to 3 | `$PY $S/gate.py cameras` |
| Shape | 4, 5 | `$PY $S/gate.py shape` |
| Parts, words, surface | 6 to 9 | `$PY $S/gate.py parts` |
| Web page | 10, 11 | `$PY $S/gate.py web` |

A gate that says STOP is the next thing to work on. Do not edit its input files to get past it. If a check does not fit this object, two review rounds are used up, or the owner wants it sooner, leave with `--go-on "why"`: the open faults are written down and you tell the owner. **Do not polish in a loop.** A test run went through three review rounds that failed every picture, mostly over differences nobody would see.

**Two files carry a long job** across breaks and fresh sessions; read both first when resuming. `parts.json` lists every part (step 1). `NOTES.md` holds the route, frame and units, decisions, the owner's words, what was tried and failed, and the next step. Update it at each gate.

Every script prints its usage in its first lines. They all share `cams.json` (solved cameras, format at the top of `scripts/camlib.py`), so any step can be swapped or redone alone. Keep your own object-specific code in the object folder.

## Steps

### 1. Look, and ask the few things photos cannot tell you

```bash
$PY $S/ingest.py "<photo folder>"      # upright copies, lens list, labelled contact sheets in sheets/
```

View every contact sheet, then open the sharpest photos full size. Write down: every separate part, what each is made of, every label, every repeated feature, which sides are missing, whether the object was moved or turned over part-way, and which photos are close-ups worth more than the rest. Count repeats (ridges, keys, teeth); never estimate them. Put the parts in `parts.json` now (format at the top of `scripts/pairs.py`), with the photos that show each best, two from different sides if you have them. Positions come later. A part you never list is a part nobody checks. Repeated parts go in per row or group: 30 to 50 entries is plenty.

Ask the owner once, briefly, only what matters here:
- Is this mark raised, sunken or just printed? Photos are ambiguous and they can touch it.
- What to leave out (stickers, straps, serial numbers, QR codes, a hand or body)?
- What do they care about most, and will anything need to move later?
- Exact make and model, for published dimensions.

If photos are still to be taken, or sides are missing, give them the list in `references/capture.md`. Asking for a missing underside beats guessing it: an invented ridge under the keyboard was wrong.

### 2. Choose the route

| Object | Route |
|---|---|
| Flat printed faces, boxes, books, panels, rows of identical parts | **Flat route.** Skip the scan. Click corners, or any spots whose place you know (a key grid is 19.05 mm), `pose_flat.py`, then `refine.py` for the low-angle photos |
| Hard parts with curves, knobs, lenses, vents | **Scan route** for cameras and heights, then build by hand |
| Smooth shell (helmet, bowl, shoe) | Scan route; heights from the smoothed scan, outlines traced by hand over its colour |
| Cloth, straps, rope | Scan route with `--ring`; trace the path, then relax it as cloth |
| Truly freeform and matte (rock, bread, carving) | The scan surface may be good enough: scan at `full`, clean and retexture. Not covered by the six builds |

Say in one line which route you chose and that measuring comes before the first Blender picture, otherwise the owner wonders where the model is ("not using blender?").

### 3. Solve the cameras

**Scan route** (Mac only, uses Apple's scanner):
```bash
$T/bin/mask photos masks                                   # look at the masks; colour-key any that fail
$PY $S/cut.py 2016 cut                                     # --skin if held in a hand, --ring 90 for cloth or plain objects
$T/bin/scan cut scan1 reduced normal                       # about 1 minute. Always do this quick one first
$PY $S/cams_from_scan.py scan1                             # focal lengths and tightened poses -> cams.json
$PY $S/views.py scan1.glb                                  # LOOK: is it one whole object?
$PY $S/audit.py scan1.glb                                  # LOOK: outline on every photo
```
**Flat route** (this also sets the frame and millimetres):
```bash
$PY $S/crop.py c.jpg --photo 5688                          # one photo with pixel rulers, for the first clicks
$PY $S/pose_flat.py faces.json                             # 4+ known spots per face. Usually places only the overhead photos
$PY $S/chain.py --o 0,0,0 --n 0,0,1 --box 0,0,0,314,119,0   # places most of the rest by itself -> seeds_auto.json
$PY $S/refine.py --seeds seeds_auto.json --tiles tiles.json      # tightens all together. Click seeds by hand only for photos chain.py missed
```
The low-angle photos are the only ones that show heights, so do not stop after `pose_flat.py`. When no photo shows the whole face, make a map from the solved cameras (`flat.py ... --best 30 --tag top`) and run `refine.py` again. Audit with a plain box of the right size, measured with `edge.py`. **Object turned over:** solve one photo of the other side from four known corners, chain the rest on that face, and use a spot or a side wall both groups see to tie them together. A test run had its underside 3% too small, and every check inside that group still agreed.

"All photos placed" is not proof. One run placed 127 of 127 and had modelled the floor. Another made two half-cameras fused together. On every object some "placed" photos were wrong. Drop them with `audit.py --drop`. If the object has repeating features, also run `shiftcheck.py`: nine keyboard photos sat whole keys sideways with sub-pixel error, and nobody noticed until after delivery.

**Gate:** click 4 or more sharp spots that the solve did not use, out towards the corners, in 3+ photos each (`proof.json`), then `gate.py cameras`. One photo with a fine middle error was 3 mm out at its near corner; only spots like these showed it.

If anything looks off here, stop and read `references/cameras.md`. Every later step inherits these errors.

### 4. Set the frame and measure

On the flat route skip `points.py --frame`: the frame is already set. Otherwise click a few clear spots in 3 to 6 photos each (`crop.py` shows the same spot in many photos with pixel rulers), then:
```bash
$PY $S/points.py picks.json --frame origin,right,up --dist origin,right,126     # millimetres and sensible axes, once, before measuring
$PY $S/flat.py top.png --o 0,0,20 --u 126,0,0 --v 0,70,0 --ppu 12 --grid 10       # true-scale map of any face, at one height
```
Long straight edges (a case, a frame, a seam): `edge.py` finds them in every photo without clicks. `lines.py` is the by-hand version. Clicks on a soft edge were 1 mm off and made good cameras look wrong.

`flat.py` works on walls, undersides and small details too, and `--grid` on a small patch gives you something to trace a logo or bracket from. The table the object stands on is a measuring plane as well: find its height from the wood grain and you have the height of the feet.

Check the finished size against a published dimension you did **not** use for scale. Published numbers are hints: they may include sticking-out jacks, and a shop listing had the book 5 mm too thin.

Measure profiles as well as heights. Buttons the owner called "too tall" had the right height but straight sides and a deep hole, where the real ones slope into a shallow dip. See `references/modelling.md`.

### 5. Blockout in Blender, early

Write one parametric `build.py` that rebuilds everything from scratch in seconds. `scripts/bkit.py` has the helpers (rounded outlines, prisms, lathes, lofts, checked booleans, materials, export). Put the big shapes in, then render through real cameras straight away:
```bash
blender -b --python-exit-code 1 --python build.py
SCALE=100 blender -b --python-exit-code 1 --python $S/shot.py -- obj.blend cams.json shots 1400 24 5722 5716
$PY $S/compare.py shots cmp.jpg            # photo | model, same camera
```
SCALE is cams units per Blender unit (100 when 1 Blender unit = 100 mm). Show the owner a blockout beside the photo now, saying plainly what is still missing (print, grain, wear).

**Gate:** `audit.py raw.glb --scale 100` to see your model's outline on the photos, mark the main shapes `"big": true`, write `sizes.json`, get them reviewed once (step 9, with `pairs.py --big`, which tells the reviewer to ignore missing lettering and finish), then `gate.py shape`. Lettering placed on a wrong shape has to be done twice.

### 6. Build the parts

Work part by part from the inventory. Anything with its own edge or depth becomes geometry; anything printed becomes redrawn print. Never paste a photo over a part that should have shape: that was the camera's "geometry a bit off" and the helmet dial's "wonky". For mechanisms, say how the thing works before modelling it, then lay all its parts on one shared axis or curve.

Read the matching section of `references/modelling.md` for your object type.

### 7. Lettering and logos

People zoom straight into the words. Read `references/lettering.md`. In short: single sharpest photo (never an average) → identify the font with `typefit.py` → set real type at the measured place (`labels.py` fits a whole keyboard or control panel at once) → one font and size per family → keep it as vectors or a distance field. Look for official vector logos first.

### 8. Surface, wear and light

Read `references/surface.md`. The rules that drew complaints when broken: only put dust and scratches where a photo shows them; strip lamp glare and shadows out of any photo texture; nothing looks real without something to reflect; painted colour is just colour, not another layer.

### 9. Compare, zoomed in, until it holds

This is the step that decides quality. For **every** labelled area and every part, crop photo and model tight (`compare.py --at X,Y,Z --half 250`) and look. Full-frame pairs "looked great" each time the owner then found faults. Include the back, underside and inside. See `references/checking.md` for checks that work and ones that lie.

When you think it holds, have it judged by someone who did not build it:
```bash
$PY $S/pairs.py obj.blend --scale 100        # one zoomed photo | model picture per part -> review/
```
It says how many reviewers to start, one per 16 pictures. Start them **all at once**, each a **fresh** agent (not a fork, which has your whole history) with only: "Read <this skill>/references/reviewer.md and follow it. The folder is <project>/review and your number is 1." Do not say what you fixed or what you expect. Each takes about 2 minutes and 90,000 tokens; then run `gate.py parts`. Every batch hides one altered picture, and the gate throws out a review that passes it. If you cannot start another agent, say that the review was your own and is weaker for it.

Only **big** faults, the ones a person notices without measuring, stop the gate. Fix all of them in one go, rebuild, run `pairs.py` again: pictures that did not change keep their verdict, so round two is short. Then stop. Small faults are in `leftovers.json`: fix the easy ones once, together, and list the rest for the owner.

Before showing it: would each visible feature survive "which photo is that from?" If not, remove it or list it as a guess.

### 10. Web version

```bash
cp $S/web/main.js . ; node $T/web/pack.mjs raw.glb obj.glb ; node $T/web/page.mjs main.js obj.glb obj.html "Name"
CAMS=cams.json SCALE=100 node $T/web/shot.mjs obj.html web/ 'cam=5722' ; $PY $S/compare.py web cmpweb.jpg 5722
node $T/web/shot.mjs obj.html web/v 'az=30&el=20&d=.4'      # also tests drag, zoom and errors
```
Review the browser version against the photos all over again: export silently drops colour nodes, text objects and shine. **Gate:** take the reviewed photos' cameras with `DSF=2`, `pairs.py obj.glb --web web/`, fresh reviewer on `review_web/`, `gate.py web`.

Then read `references/web.md` before promising sizes or speed. File size is not phone memory, and a Mac at 60 fps says nothing about a phone.

### 11. Hand over

Passing the gates means the checks found nothing. The owner's eye is the last check and overrules them. Short and plain: the picture or page, what is a guess, what was left out, what was never photographed. Check no Blender, Chrome or Python process of yours is still running, and delete your own scratch files.

For a making-of film or a realistic turntable, read `references/film.md`.

## Working with the owner

- **When they doubt something, test it; do not reassure.** Almost every "is this a bit off?" was right: ghost smears, a switch sticking out, a broken number.
- **Recheck the neighbourhood after a fix.** "Why still some shadowy things there" came from fixing one ring and not what was around it.
- **Show pictures instead of terms.** Side by side with the photo, at most 1600 px wide so it displays in chat.
- **Say the expected minutes before any slow render** and get approval on a quick version first.
- **Best effort means finish**, not lower accuracy. "Good enough" on one item is not an invitation to keep polishing it.
- **Do only the accepted part** of what you offered. Do not touch the owner's other objects.
- **Never say "no shapes were simplified" or "checked against nine photos" unless it is true of the final version.** Both were said here and were wrong.

## References

| File | Read when |
|---|---|
| `references/capture.md` | Photos still to be taken, or gaps to fill |
| `references/cameras.md` | Any doubt about scans, poses, focal length; two photo sets that will not merge |
| `references/modelling.md` | Before building; sections per object type |
| `references/lettering.md` | Any text, logo, label or barcode |
| `references/surface.md` | Materials, wear, light, colour matching, baked shading |
| `references/checking.md` | Before showing anything; when a check passed but it still looks wrong |
| `references/reviewer.md` | Give to the fresh reviewer agent; not for the builder |
| `references/web.md` | GLB size, phone speed, loading, several objects on one page |
| `references/film.md` | Making-of video, turntable, realistic finale |
| `references/pitfalls.md` | Something broke: symptom → cause → fix, and tool quirks |
