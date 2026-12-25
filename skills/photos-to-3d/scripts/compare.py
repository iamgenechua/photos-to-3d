"""compare.py <shotDir> <out.jpg> [name[@x0,y0,x1,y1] ...] [--at X,Y,Z --half PX] [--spots 'X,Y,Z X,Y,Z'] : photo | render, same camera, same crop, from shot.py output (or same-size browser shots).
@crop is in photo pixels, --at crops round a 3D point. Lens distortion is taken out of the photo so both line up. Prints one middle colour for the whole object, which means nothing if it has several colours: --spots prints the colour at each given 3D point instead.
Crop tight. Full-frame pairs look fine while lettering, edges and part shapes are wrong; that is how nearly every fault the owner found got past the builder."""
import argparse, os, time
from camlib import *
A = argparse.ArgumentParser(); A.add_argument('dir'); A.add_argument('out'); A.add_argument('names', nargs='*'); A.add_argument('--at'); A.add_argument('--spots', default=''); A.add_argument('--half', type=int, default=400); A.add_argument('--cell', type=int, default=900); import re, sys; sys.argv = [re.sub(r'^(?=-[\d.]+,)', ' ', x) for x in sys.argv]; a = A.parse_args(); cs = Cams(); R, lab = [], []
for q in a.names or sorted(f[:-4] for f in os.listdir(a.dir) if f.endswith('.png')):
    n, _, box = q.partition('@'); f = f'{a.dir}/{n}.png'
    if not os.path.exists(f): print(n, 'has no render'); continue
    X0 = json.load(open(f'{a.dir}/{n}.json')); c = cs.p[n]; r = cv2.imread(f, -1); k = r.shape[1] / (X0[2] - X0[0]); ph = photo(n)
    if c['k1'] or c['k2']: ph = cv2.undistort(ph, np.array([[c['f'], 0, c['cx']], [0, c['f'], c['cy']], [0, 0, 1.]]), np.array([c['k1'], c['k2'], 0, 0]))
    for q3 in a.spots.split():
        w = cs.proj(np.array([float(v) for v in q3.split(',')]), n) if not (c['k1'] or c['k2']) else (lambda Y: Y[:2] / Y[2] * c['f'] + [c['cx'], c['cy']])(c['R'] @ np.array([float(v) for v in q3.split(',')]) + c['t']); g = lambda im, x, y, h: im[int(y - h):int(y + h) + 1, int(x - h):int(x + h) + 1, :3].reshape(-1, 3) if h < x < im.shape[1] - h and h < y < im.shape[0] - h else (); A_, B_ = g(ph, *w, 8), g(r, (w[0] - X0[0]) * k, (w[1] - X0[1]) * k, max(2, 8 * k)); print(f'  {n} at {q3}: photo', np.median(A_, 0)[::-1].round() if len(A_) else 'outside the picture', ' model', np.median(B_, 0)[::-1].round() if len(B_) else 'outside the picture')
    if a.at: u = cs.proj(np.array([float(v) for v in a.at.split(',')]), n); b = [u[0] - a.half, u[1] - a.half, u[0] + a.half, u[1] + a.half]
    else: b = [float(v) for v in box.split(',')] if box else X0
    b = [max(b[0], X0[0]), max(b[1], X0[1]), min(b[2], X0[2]), min(b[3], X0[3])]
    if b[2] - b[0] < 20 or b[3] - b[1] < 20: print(n, 'crop is outside the render'); continue
    p = ph[int(b[1]):int(b[3]), int(b[0]):int(b[2])]; rr = r[int((b[1] - X0[1]) * k):int((b[3] - X0[1]) * k), int((b[0] - X0[0]) * k):int((b[2] - X0[0]) * k)]; s = a.cell / max(p.shape[:2]); wh = (int(p.shape[1] * s), int(p.shape[0] * s)); p = cv2.resize(p, wh, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); rr = cv2.resize(rr, wh, interpolation=cv2.INTER_AREA if rr.shape[1] > wh[0] else cv2.INTER_CUBIC)
    al = rr[..., 3:] / 255. if rr.shape[2] == 4 else np.ones(rr.shape[:2] + (1,)); on = al[..., 0] > .95 if rr.shape[2] == 4 and r[..., 3].min() < 250 else np.zeros(rr.shape[:2], bool); a.spots or print(n, 'object RGB  photo', np.median(p[on], 0)[::-1].round() if on.any() else '-', ' render', np.median(rr[..., :3][on], 0)[::-1].round() if on.any() else '-', f'  {"" if on.any() else "(no see-through background: pick spots by hand for colour)"} picture is {(time.time() - os.path.getmtime(f)) / 60:.0f} min old')
    R += [p, (rr[..., :3] * al + 90 * (1 - al)).astype(np.uint8)]; lab += [f'{n} photo', f'{n} model']
if R: sheet(R, 2 if len(R) <= 6 else 4, a.out, lab)
