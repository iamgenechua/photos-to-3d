# Pitfalls by symptom

## Shape and picture

| Symptom | Usual cause | Fix |
|---|---|---|
| Melted, wobbly edges | Scan geometry in the model | Trace and rebuild |
| Dark smears, rings, ghost behind a logo | Baked shading | Look with it off. See `surface.md` |
| Dark stains or woven look on a patch | Faces inside out | `outward()` |
| Black flat faces after a boolean | Averaged normals | Sharp by angle, weighted normals (`shade()`) |
| Rays or wedges across flat glossy areas | Simplified mesh | Do not simplify; fewer segments |
| Speckle or flicker | Two surfaces at one height, or a tiny near distance | Offset or join; raise near |
| Part missing in one version only | Boolean silently failed | Asserts, nudge cutters |
| Bits of table on edges | Texture bleeds past the part | Fill the border with clean material |
| Labels all slightly wide | Map stretched, not the font | Fix the map |
| Label edges jagged | Lossy distance field | Lossless |
| Part looks "too tall" | Side slope or hole depth, not height | Measure the profile |
| Looks fake, cause unclear | No reflections, no grain, uniform light | Room light first |
| Print shifted on a raised panel | Read from a map at another height | Map at its own height |
| Photo and model agree in one photo only | That camera is off | `crop.py` across photos |
| Fine in the middle of a photo, off at one corner | Lens centre moved, or distortion ignored | `refine.py --centre`, prove on unused spots |
| Model outline lies on its side or is tiny in `audit.py` | Blender's GLB has y up and other units | `audit.py raw.glb --scale 100` |
| Spike on an unwrapped shell | Index wrapped round at the pole | Clamp it |
| Seam on an unwrapped shell | Texture coordinate jumps from 1 to 0 | Add 1 per face corner; do not split vertices |

## Tools

**Blender 5.x**
- Always `--python-exit-code 1`, or a failed script still looks like success.
- Engine is `BLENDER_EEVEE`. `Mesh.shade_smooth_by_angle` is gone, use `set_sharp_from_angle`. `use_nodes` warns; removed in 6.0.
- GPU: set the type, then `get_devices()`, then enable.
- Imported GLB rotation sits on the parent: use `matrix_world`.
- No scipy inside. Do heavy maths outside and pass arrays in files.
- Vertex colour only exports with `export_vertex_color='MATERIAL'`.
- Build meshes in one go from arrays, not by operators: one build fell from 125 s to 20 s.

**OpenCV 5**
- `cv2.projectPoints` on dense grids eats gigabytes (5.7 GB for 24M points) because it always builds a Jacobian. Use `Cams.proj`.
- `USAC_MAGSAC` homography and `SOLVEPNP_SQPNP` failed on good data. Plain `RANSAC` with many iterations, then `SOLVEPNP_IPPE` for flat faces and refine. Do not swallow `cv2.error`.
- `remap` fails above 32,767 rows. Work in strips.
- `cv2.setNumThreads(1)` inside process pools.
- Read photos with one orientation rule everywhere. `ingest.py` makes them upright once, so no script needs to care.

**Memory.** Process at 10 to 15% CPU for minutes is swapping, not working. Usually one step is holding far too much. Fix that step, tell the owner plainly, check for leftovers.

**Shell on a Mac**
- `ls` may be aliased and hang: `/bin/ls`. zsh stops on unmatched globs and does not split `$var`.
- Chaining with `;` hides failures; use `&&`, and delete old outputs first.
- Scripted text edits: assert exactly one match. Two silently did nothing.
- Two parallel jobs writing one JSON file race. Write aside, then swap.
- Stop only processes you started, by name. Do not `pkill` every headless Chrome.

**Headless Chrome.** `--use-angle=metal --enable-gpu`, wait for `window.ready`. Shoot pages one at a time: background tabs pause. Frame rates measured with several running mean nothing.

**three.js 0.188.** `PCFSoftShadowMap` is gone. Changing the number of lamps rebuilds every material.

**Python.** Very new versions lack wheels for open3d, triangle and pyclipper; meshpy, shapely and mapbox_earcut install with `--only-binary :all:`. `trimesh.apply_transform` on a Scene does not move vertices: flatten first.

**Long work.** These builds outlast one context window. Keep decisions as files: parameter blocks, `picks.json`, frozen fits, a short `NOTES.md` in the object folder with what is done, what is guessed, and the exact rebuild commands.
