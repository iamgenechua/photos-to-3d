# Web and phone

## Two different budgets

**Download** is the file. **Phone cost** is unpacked pictures (width x height x 4 x 1.33 bytes, however small the file) plus triangles **drawn** times (1 + shadow lamps). `pack.mjs` prints all of them.

| Object | Download | Pictures in memory |
|---|---|---|
| Camera | 1.5 MB | 56 MB |
| Controller | 2.0 MB | 129 MB |
| Keyboard | 1.2 MB | 149 MB |

- Shrink pictures inside the file. Shrinking them on load does not lower the peak.
- Copies that share a mesh save download, not drawing: 75k keyboard triangles draw as 363k.
- One good file per object. The small and sharp versions could not be told apart, so a swap is wasted effort. Offer sharp as a backup.
- Sizes that satisfied a picky owner: 0.6 to 2 MB each. A limit is a ceiling that bends for a complex object, not a target.

## Shrinking without damage

1. **Build with fewer segments** and cut away hidden parts. Best by far.
2. Drop unused UV sets before welding. One left-over set blocked simplifying completely (41,472 to 41,472; after dropping, 5,045).
3. Pictures: webp, or AVIF for about half the size at equal quality (iOS 16.4 and later). Always encode from lossless masters. Distance fields stay lossless.
4. Simplify last, with normals weighted, an absolute error, and settings **per material**. Glossy paint shows everything, hidden foam nothing. When it looks blotchy, raise the normal weight before tightening the error. `pack.mjs raw.glb out.glb .0005 2`.
5. Position 16 bits, normals 12 or more, UV 14. Default 14/10 marked smooth keycaps.
6. Compare against the photos and against low-angle views, not only against the big version.
7. GLB geometry compresses further with brotli (up to 43% on geometry-heavy files). Check that the host really does it for `.glb`.

Voxel-like foam would not simplify normally: join by position, sloppy simplify, rebuild normals.

## Two things to look for in the viewer

- **Fine dots in soft shadow on plain pale parts**, seen when zoomed in: `shadow.radius` too high for one lamp. 2 is clean, 6 was not.
- **Cream or pale plastic going white**: the template's brightness was tuned on dark objects. For pale ones start at `e` 1.25 and `key` 6, and compare a cream spot with `compare.py --spots`.

## Export traps

- Colour nodes between a texture and the shader vanish. Bake them in first (wheels came out 1.6 times too bright).
- Text objects are not exported. Convert to mesh.
- Boolean modifiers add their own empty UV layer first.
- `dedup()` can merge untextured materials that you tell apart by name. Limit it to accessors, meshes and textures.
- Tiled UVs outside 0 to 1 are not compacted. Normalise and use a texture transform.
- Files opened from disk flip some images: `ImageBitmap` ignores `flipY`.

## Look

`web/main.js` is a good start: AgX with contrast put back, window-shaped reflections, one soft shadow lamp. Copy it into the project, put per-material fixes in `dress()`. Each material patched with `onBeforeCompile` needs its own `customProgramCacheKey`. Fade fine detail with `fwidth` when it is smaller than a pixel, or seams go dotted. Shadow stripes on shallow curves: raise bias and normal bias, and export exact normals. Set the camera's near distance to something close to the object (.05 or more on a unit-sized object): a tiny one makes thin layers flicker.

## Several objects on one page

Six objects at 60 fps on the Mac "definitely didn't feel snappy" on the phone: 660k triangles with five shadow lamps, about 4M a frame. The owner refused both easy ways out (pictures first; only draw what moves). Treat interaction as a requirement and cut the cost per frame:

- One renderer and canvas, each object in its own cell (scissor) with **its own scene**, room and lamp.
- One soft lamp instead of five; two only where one visibly loses something.
- Lighter geometry and half-size pictures. 4.7M triangles a frame became 0.56M.
- Reuse each object's approved materials by code, never retype them.

Loading went from 10.5 s to 1.1 s on the phone: one file per object, show each as soon as it is ready, prepare all in parallel as they arrive, `compileAsync` before first draw. Placeholder stills gained 0.2 s and were not worth it.

- Put the timings on the page itself (files in, first 3D, all 3D, fps). One phone screenshot then tells you what to cut.
- Simulated slow phones are for comparing two versions, never for promising a time: 3.9 s simulated, 10.5 s real.
- Use a new filename for each test page, or the phone shows the old one.
- **Watch the load-in frame by frame**, not just the finished page. A dark box flashed for a few frames because building reflections had changed the clear colour. Set the clear colour before every full clear.

Only claim phone results that came from the owner's phone. Untested so far: older phones, mobile data.
