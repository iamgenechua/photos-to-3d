# Making-of film, turntable, realistic stills

Method: three.js frames, each a pure function of its time, drawn in headless Chrome piped to ffmpeg, with an optional Blender ending.

## What the owner wanted (after several rejected cuts)

One object per film, 60 to 66 s, **one unbroken shot**:
1. A real photo full screen, pull back to all the photos.
2. One readable spot found in 12 of them, photos fly to where they were taken, sight lines cross at one point.
3. All matched points, then the dense cloud.
4. The whole object stays in view as a faint ghost while it is built part by part: outline, pull up, real surface, with real dimensions, and that part's outline drawn on the photos.
5. Back to the opening photo's position, wipe between photo and 3D.
6. Dark studio turntable with light sweeping across.

Give each object one stage only it can have (panel flattened from 12 photos, cloth relaxing, profile spinning into a wheel).

Rejected, and why: a quiz opening with sentence captions ("infantilising"); starting from the finished mesh ("not from nothing, just from photos"); a montage of 14 shots ("skipping to disconnected parts"); narrating captions ("AI slop").

**Words on screen: a noun and a count.** "101 photos aligned". "1,850 points mapped / 6,882 matches". "mode dial / 63 photos". If a line explains the picture, delete it. Agree the word list before rendering.

Every graphic comes from real data. Count only photos that passed the pose audit. Never caption something as measured if it was the ruler.

## Order of work

1. Pose audit. 2. Matched points redone from the photos using solved cameras (Apple does not hand out its own): SIFT, rootSIFT, ratio .84, 3 to 4 px from the sight line, at least 3 views. 1 to 5 minutes. 3. Dense cloud. 4. Quick film, about 100 s to render. **Show it.** 5. After approval only, the Blender ending, with the expected minutes said beforehand.

## Blender ending

- Light and render the **original** .blend, not the re-imported web file. Export the film's own camera path so the cut is seamless. Re-export after any timing change.
- 12 to 24 samples with denoising look the same as 48. 1.5 to 2.2 s a frame at 1080 x 1350 on an M4, so 540 frames take 14 to 19 minutes. Test three frames in a row plus a zoomed crop.
- Two Blenders at once were no faster and ate the memory. Run one.
- Render even frames, then odd: the whole move can be checked halfway.
- First frame lit like the photo (big window from the photo's bright side), then fade over about 2.6 s to the dark studio.
- Match colours by sampling the same 5 or 6 spots in photo and render. The final wipe is also a last model check: it exposed a sticker that had never been modelled.
- Things that sit look good on a mirrored floor. A belt looked "balanced on its tip"; no floor there.
- Hide the horizon: world black to the camera, floor fading to black with distance.

## Flicker and jumps

- Thin layers fight when the near distance is tiny. Set near and far for each stage from the real distance, then recheck the closest shot, as a near plane set too far cuts the nearest part off. Depth offsets tuned by hand change meaning when near and far change.
- `flick.py film.mp4 31 3 map.png --hide <words area>`. Went from 124 to 2 on the pads (measured over the original stretch). A whole-frame jump check passed the same fault.
- One-frame 180 degree flips: rotation blending takes the shortest path and switches sides. Fix the turning direction explicitly.
- Frames render in parallel, so each must depend only on its time. No carried state, seeded randomness.
- JPEG frames into ffmpeg need `in_range=full:in_color_matrix=bt601:out_color_matrix=bt709`, or the film turns green.
- Look at stills at chosen times, then neighbouring frames of fine detail. No one watched a film play except the owner; say so.

Before naming a detail in a caption or a message, look at it full size. "Woodstock" was Snoopy's foot.
