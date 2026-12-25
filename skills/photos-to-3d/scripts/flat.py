"""flat.py <out.png> --o X,Y,Z --u X,Y,Z --v X,Y,Z --ppu N [--names a,b] [--best K] [--grid STEP] : true-to-scale flat picture of any flat face, sampled from the photos.
o = bottom-left corner, u and v = the edges to the right and up (full length, object units). ppu = pixels per unit (16-24 per mm for lettering).
Default blends the most square-on photos (good for colour and layout). --best 1 takes only the single sharpest photo: use that for lettering, blending softens edges.
--grid labels are object coordinates when the edges run along two axes, otherwise distances from the o corner.
--tag NAME also adds the picture to flats.json, so refine.py can match against it: do this once the first cameras are solved, to get one map of a whole face no single photo shows.
Things not on that plane come out shifted: a map is only sharp at its true height, so make one per height."""
import argparse
from camlib import *
A = argparse.ArgumentParser(); A.add_argument('out'); [A.add_argument('--' + k, required=True) for k in 'ouv']; A.add_argument('--ppu', type=float, required=True); A.add_argument('--names', default=''); A.add_argument('--best', type=int, default=4); A.add_argument('--grid', type=float, default=0); A.add_argument('--tag', default='')
import sys, re; sys.argv = [re.sub(r'^(?=-[\d.]+,)', ' ', x) for x in sys.argv]; a = A.parse_args(); vec = lambda s: np.array([float(x) for x in s.split(',')]); o, u, v = vec(a.o), vec(a.u), vec(a.v); cs = Cams(); lu, lv = np.linalg.norm(u), np.linalg.norm(v); W, H = int(lu * a.ppu), int(lv * a.ppu)
if W * H > 9e7 or max(W, H) > 32000: sys.exit(f'{W}x{H} is too big, lower --ppu or split the area')
nrm = np.cross(u, v); nrm /= np.linalg.norm(nrm); gx, gy = np.meshgrid((np.arange(W) + .5) / W, 1 - (np.arange(H) + .5) / H); X = o + gx[..., None] * u + gy[..., None] * v; q = o + np.array([[.5, .5], [0, 0], [1, 0], [0, 1], [1, 1]]) @ np.array([u, v]); L = []
for n in (a.names.split(',') if a.names else cs.names):
    C = cs.center(n) - q[0]; cos = C @ nrm / np.linalg.norm(C)
    if cos < .2: continue
    s = cs.seen(q, n).mean(); d = max(lu, lv) * 1e-3; J = np.array([cs.proj(q[0] + d * e, n) - cs.proj(q[0], n) for e in (u / lu, v / lv)]) / d; L.append((float(np.linalg.svd(J, compute_uv=False)[-1]) * (s if a.best > 1 or s > .75 else 0), n, cos))
L = [l for l in sorted(L, reverse=True) if l[0] > 0][:max(a.best, 1)]
if not L: sys.exit('no solved photo sees this face')
print('used (real px per unit):', {n: round(s, 1) for s, n, _ in L}); acc = np.zeros((H, W, 3), np.float32); wt = np.zeros((H, W), np.float32)
for s, n, cos in L:
    P = np.concatenate([cs.proj(X[k:k + 2000], n) for k in range(0, H, 2000)]).astype(np.float32); c = cs.p[n]; im = cv2.remap(photo(n), P[..., 0], P[..., 1], cv2.INTER_CUBIC); ok = (P[..., 0] > 2) & (P[..., 1] > 2) & (P[..., 0] < c['w'] - 3) & (P[..., 1] < c['h'] - 3); w = np.clip(cv2.distanceTransform(ok.astype(np.uint8), cv2.DIST_L2, 3) / 60, 0, 1) * (s * cos) ** 6; acc += im * w[..., None]; wt += w
im = np.clip(acc / np.maximum(wt, 1e-12)[..., None], 0, 255).astype(np.uint8); cv2.imwrite(a.out, im)
if a.grid:
    # lines sit on round object coordinates, so a reading needs no offset added
    g = im.copy(); iu, iv = int(np.abs(u).argmax()), int(np.abs(v).argmax()); real = abs(u[iu]) > .999 * lu and abs(v[iv]) > .999 * lv
    for e, l, i, hor in ((u, lu, iu, 1), (v, lv, iv, 0)):
        o0, sg = (o[i], np.sign(e[i])) if real else (0., 1.); lo, hi = sorted((o0, o0 + sg * l))
        for q in np.arange(np.ceil(lo / a.grid - 1e-6), np.floor(hi / a.grid + 1e-6) + 1) * a.grid:
            d = (q - o0) * sg * a.ppu; p = int(round(d if hor else H - d)); cv2.line(g, (p, 0) if hor else (0, p), (p, H) if hor else (W, p), (110, 110, 110), 1); at = (p + 2, 12) if hor else (2, p - 3); [cv2.putText(g, f'{round(float(q), 3):g}', at, 0, .42, c, t, cv2.LINE_AA) for c, t in (((0, 0, 0), 3), ((0, 255, 255), 1))]
    cv2.imwrite(a.out.rsplit('.', 1)[0] + '_grid.png', g); print('grid labels:', f"object {'xyz'[iu]} across, {'xyz'[iv]} up" if real else 'distance from the o corner')
if a.tag:
    F = [f for f in (load('flats.json') if os.path.exists(path('flats.json')) else []) if f['name'] != a.tag]; cv2.imwrite(path(f'flat_{a.tag}.png'), im); save('flats.json', [dict(name=a.tag, photo='', o=(o + v).tolist(), eu=(u / lu).tolist(), ev=(-v / lv).tolist(), ppu=a.ppu, w=W, h=H)] + F)
print(f'wrote {a.out} {W}x{H}, empty {float((wt == 0).mean()):.0%}')
