# Lettering, labels and logos

Photo pixels never hold up as lettering. They carry one light direction, blur, noise and a slightly wrong place. Redraw everything, using photos for what it says, where it sits, how big, what angle, and which font.

## Order of preference

1. **Official vector.** Logos are often inside the maker's own app or manual: the controller's came as SVG from its installed desktop software. Check what is already on the machine before tracing.
2. **Real type**, for anything in a normal typeface.
3. **Combined photos**, for one-off glyphs and icons with no vector: 4 to 10 flattened photos, aligned to well under a pixel, median, threshold, then trace. This is the only place where averaging is right.
4. **Cut geometry**, for engraved or embossed text. Ask whether it is sunken; owners know by touch.

## Setting type

```bash
$PY $S/flat.py word.png --o ... --u ... --v ... --ppu 20 --best 1     # one word, the single sharpest unobstructed photo
$PY $S/typefit.py word.png fit.jpg "BEAT SYNC"                      # --light for white on dark
```

**Many labels at once** (keycaps, control panels): find the font with `typefit.py` on one or two clear words, then `labels.py labels.json --font Arial`. It picks one size per family over all its labels together and takes each position from several photos. 54 key legends took 20 seconds. Look at `sheets/labels.jpg` before using it.

- Under about 15 real px per mm there is nothing to trace; type is the only way. `flat.py` prints the real figure.
- The lowest score is not always right. Look at the sheet: arm lengths, the foot of the 1, the leg of the R, the shape of the G. Font files on the Mac include Arabic and system faces that can score well by accident.
- The width/height figure should be close to 1.00. Say a set of labels all come out 1.03: the map is stretched, not the font. A few percent of false stretch in the controller's back map was found that way.
- **One font, one size, one baseline per family.** Take only positions from each label's own fit. Individually fitted labels look uneven.
- Split a line into words and place each at its measured x; spacing differs from the font's own.
- Helvetica Neue Bold and Condensed Bold, Arial, PT Sans and Noto Sans SC covered most product print so far.
- Freeze the fit in a file once good. A small threshold change later moved a label by 0.3 mm and broke the hand touch-ups on it.

## Print on paper (covers, packaging)

Ink = local paper brightness minus the darkest channel, threshold at half of the *locally* darkest ink so thin strokes survive. Straighten by the text's own baselines (find letters, group rows, one smooth warp), or lines visibly wave. A straight-on photo from further away can beat a close-up, because phones over-sharpen close-ups.

## Glossy labels

Divide out the local background to remove glare, straighten by the label's own ruled lines, reduce to two tones. Glare sits in different places in different photos, so combine readings of each line before asking for a new photo. Then rebuild as type. Real smudges on tiny functional text look like modelling faults: retype clean unless the owner wants them.

Serial numbers, QR codes and barcodes: ask. If they should not be real, change them and check that a QR reader fails.

## Keeping it sharp at any zoom

Use a distance field: `sdf.py artwork.png out.png 4096`. Draw the artwork at 3 to 5 times that size. One lossless file of about 400 KB held the whole top of the controller.

- Lossless only. "Near lossless" turned letter edges jagged.
- Keep a plain coverage channel for when the word is tiny on screen.
- In the shader sample outside any `if`, or a dashed line appears along edges.
- Below about 7 px per mm small print breaks up, even as a distance field. Judge at the closest zoom the viewer allows.
- Print drawn in a page's own shader means the GLB looks blank in other viewers. Say so when handing over, and keep a baked picture in the .blend.

The simple alternative is thin polygons lifted .0008 of the size off the surface. Crisp at any zoom, fine for a few logos.

## Check

Go through every word against the photo without being asked: spelling, font, size, position, angle, and whether it runs under a rounded edge. The lens "35" was broken, 25% too wide and 2 mm off until the owner asked.
