"""audit.py <mesh.glb> [--names a,b] [--big] [--drop a,b] [--scale 100] : draws the mesh outline on every photo through its solved camera -> sheets/audit_*.jpg, with overlap against the mask.
A photo being "placed" does not mean it is placed right. Look at the sheets, then --drop the wrong ones (marks ok=false). Works for the scan and for your own model: a GLB saved by Blender has y up and Blender units, so give it --scale (cams units per Blender unit), which also turns it back."""
import argparse
from camlib import *
from concurrent.futures import ThreadPoolExecutor
A = argparse.ArgumentParser(); A.add_argument('mesh', nargs='?'); A.add_argument('--names', default=''); A.add_argument('--big', action='store_true'); A.add_argument('--drop', default=''); A.add_argument('--scale', type=float); a = A.parse_args()
if a.drop:
    d = load('cams.json'); [d['photos'][n].update(ok=False) for n in a.drop.split(',')]; save('cams.json', d); print('marked wrong:', a.drop)
if a.mesh:
    cs = Cams(); V, F, _, _ = mesh(a.mesh); V = V if a.scale is None else a.scale * V[:, [0, 2, 1]] * [1, -1, 1]; ns = a.names.split(',') if a.names else cs.names; L = 1800 if a.big else 640
    def one(n):
        c = cs.p[n]; k = L / max(c['w'], c['h']); W, H = round(c['w'] * k), round(c['h'] * k); im = cv2.resize(photo(n), (W, H), interpolation=cv2.INTER_AREA); u, z = cs.proj(V, n, True); D, I, _ = rast(u * k, z, F, W, H); s = (I >= 0).astype(np.uint8)
        e = cv2.findContours(s, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]; cv2.drawContours(im, e, -1, (0, 255, 0), 1 + (L > 1000)); d = np.where(I >= 0, D, 0); j = (np.abs(cv2.Laplacian(d, cv2.CV_32F)) > .02 * np.ptp(V, 0).max()) & (cv2.erode(s, np.ones((5, 5))) > 0); im[j] = (0, 160, 255)
        m = maskof(n, (W, H)); iou = -1. if m is None else float((m & (s > 0)).sum() / max(1, (m | (s > 0)).sum())); return n, im, iou
    with ThreadPoolExecutor(6) as e: R = sorted(e.map(one, ns), key=lambda r: r[2])
    st = 6 if a.big else 24
    if all(r[2] < 0 for r in R): print('no masks here: judge the outlines by eye')
    else: print('overlap with mask, worst first:', '  '.join(f'{n}:{q:.2f}' for n, _, q in R[:20]))
    for k in range(0, len(R), st): sheet([r[1] for r in R[k:k + st]], 2 if a.big else 6, path(f'sheets/audit{"_big" if a.big else ""}_{k // st}.jpg'), [f'{r[0]} {r[2]:.2f}' if r[2] >= 0 else r[0] for r in R[k:k + st]])
