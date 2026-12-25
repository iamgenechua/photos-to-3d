"""chain.py --o X,Y,Z --n X,Y,Z --box X0,Y0,Z0,X1,Y1,Z1 [--names a,b] [--near 5] : places leftover photos from ones already solved, with no clicks -> seeds_auto.json, ready for refine.py --seeds.
o, n = a point on a flat face and the way it looks. box = the part of that face to use, a little inside its edges. Matches print and texture between a solved photo and an unsolved one taken close to it, then uses the new one for the next.
Run it after pose_flat.py, before clicking seeds by hand. On an object turned over: solve one underside photo from 4 known corners first, then chain the rest on that face.
Repeats (keys, tiles) can still pull a photo one step sideways: run shiftcheck.py after refine.py."""
import argparse, re, sys, time
from camlib import *
from concurrent.futures import ThreadPoolExecutor
sys.argv = [re.sub(r'^(?=-[\d.]+,)', ' ', x) for x in sys.argv]; A = argparse.ArgumentParser(); [A.add_argument('--' + k, required=True) for k in ('o', 'n', 'box')]; A.add_argument('--names', default=''); A.add_argument('--near', type=int, default=5); a = A.parse_args(); v = lambda s: np.array([float(x) for x in s.split(',')]); O, N, B = v(a.o), v(a.n), v(a.box).reshape(2, 3); N /= np.linalg.norm(N); lo, hi = B.min(0) - 1e-6, B.max(0) + 1e-6; t0 = time.time(); cv2.setNumThreads(1)
cs = Cams(); PH = load('photos.json'); order = sorted(PH); at = {n: i for i, n in enumerate(order)}; todo = [n for n in (a.names.split(',') if a.names else order) if n not in cs]; lens = {}; [lens.setdefault(c.get('lens'), []).append((c['f'] / c['w'], c['k1'])) for c in cs.p.values()]; lens = {l: np.median(q, 0) for l, q in lens.items()}
Q = {n: (cs.p[n]['R'], cs.p[n]['t']) for n in cs.names if (cs.center(n) - O) @ N > 0}
if not Q or not todo: sys.exit('no solved photo sees this face' if not Q else 'no photos left to place')
def par(n):
    p = PH[n]; f, k1 = lens.get(p['lens'], (p['f'] / p['w'], 0.)); f *= p['w']; return np.array([[f, 0, p['w'] / 2], [0, f, p['h'] / 2], [0, 0, 1.]]), np.array([k1, 0, 0, 0.])
def feat(n): g = cv2.cvtColor(photo(n, .5), cv2.COLOR_BGR2GRAY); k, d = cv2.SIFT_create(8000, contrastThreshold=.01).detectAndCompute(cv2.createCLAHE(3, (12, 12)).apply(g), None); return np.array([p.pt for p in k]) * 2 + .5, np.sqrt(d / np.maximum(d.sum(1, keepdims=True), 1e-9))
use = sorted(set(todo) | {n for n in Q if min(abs(at[n] - at[m]) for m in todo) <= a.near})
with ThreadPoolExecutor(6) as e: F = dict(zip(use, e.map(feat, use)))
def lift(n):
    u, d = F[n]
    if n in cs: X = cs.onplane(u, n, O, N); C = cs.center(n)      # with its own solved lens centre: stabilised ultrawide photos are off by up to 300 px
    else: K, dc = par(n); R, t = Q[n]; q = cv2.undistortPoints(u[:, None], K, dc)[:, 0]; w = np.c_[q, np.ones(len(q))] @ R; C = -R.T @ t; X = C + w * (((O - C) @ N) / (w @ N))[:, None]
    ok = ((X > lo) & (X < hi)).all(1) & ((X - C) @ N < 0); return X[ok], d[ok]
def one(n):
    best = None
    for m in sorted((m for m in Q if m in F and abs(at[m] - at[n]) <= a.near), key=lambda m: abs(at[m] - at[n]))[:6]:
        X, D = lift(m); u, d = F[n]
        if len(X) < 20: continue
        M = [p for p, q in cv2.BFMatcher().knnMatch(D, d, k=2) if p.distance < .8 * q.distance]
        if len(M) < 15: continue
        x, w = X[[p.queryIdx for p in M]], u[[p.trainIdx for p in M]]; K, dc = par(n); ok, r, t, inl = cv2.solvePnPRansac(x, w, K, dc, iterationsCount=5000, reprojectionError=PH[n]['w'] / 350, confidence=.9999, flags=cv2.SOLVEPNP_EPNP)
        if not ok or inl is None or len(inl) < 20: continue
        i = inl.ravel(); r, t = cv2.solvePnPRefineLM(x[i], w[i], K, dc, r, t); R = cv2.Rodrigues(r)[0]
        if (-R.T @ t.ravel() - O) @ N <= 0 or (np.sort(np.ptp(x[i], 0))[1:] < .3 * np.sort(hi - lo)[1:]).any(): continue      # matches over a small patch only: the far side would swing off
        if best is None or len(i) > best[0]: best = (len(i), m, R, t.ravel(), x[i], w[i])
    return n, best
seeds = {}
while todo:
    with ThreadPoolExecutor(6) as e: G = [(n, b) for n, b in e.map(one, todo) if b]
    if not G: break
    for n, b in G: Q[n] = b[2:4]; j = np.random.default_rng(0).permutation(len(b[4]))[:80]; seeds[n] = np.c_[b[5][j], b[4][j]].round(2).tolist(); print(f'{n} from {b[1]}, {b[0]} points')
    todo = [n for n in todo if n not in Q]
save('seeds_auto.json', seeds); print(f"placed {len(seeds)} in {time.time() - t0:.0f}s.", 'Not placed, click seeds for these or leave them: ' + ','.join(todo) if todo else 'None left')
