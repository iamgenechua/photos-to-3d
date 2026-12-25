"""shiftcheck.py marks.json --step X,Y,Z [--step2 X,Y,Z] [--range 5] : catches cameras locked one or more whole repeats sideways (keys, knobs, vents, tiles, weave).
Such cameras look sub-pixel good, because every repeat looks alike. marks.json {"light":[[X,Y,Z],...], "dark":[[X,Y,Z],...]}: object points that should be clearly lighter and darker (cream keys against grey ones, print against blank). Add "normal":[0,0,1], the way the marked face looks, when some photos show the other side: those cannot see the marks and are left out instead of called suspect.
Each photo is tested with the points moved by whole steps; if a shifted version separates light from dark better than the unshifted one, that camera is wrong."""
import argparse
from camlib import *
from concurrent.futures import ThreadPoolExecutor
import re, sys; sys.argv = [re.sub(r'^(?=-[\d.]+,)', ' ', x) for x in sys.argv]
A = argparse.ArgumentParser(); A.add_argument('marks'); A.add_argument('--step', required=True); A.add_argument('--step2'); A.add_argument('--range', type=int, default=5); a = A.parse_args(); v = lambda s: np.array([float(x) for x in s.split(',')]); M = load(a.marks); L, D = np.array(M['light'], float), np.array(M['dark'], float); s1 = v(a.step); s2 = v(a.step2) if a.step2 else None; cs = Cams()
def one(n):
    if 'normal' in M and (cs.center(n) - L.mean(0)) @ np.array(M['normal'], float) <= 0: return n, None      # the marks face away from this camera
    k = 1000 / max(cs.p[n]['w'], cs.p[n]['h']); im = cv2.GaussianBlur(cv2.cvtColor(photo(n, k), cv2.COLOR_BGR2GRAY), (0, 0), 2).astype(float); h, w = im.shape; R = []
    for i in range(-a.range, a.range + 1):
        for j in ((-1, 0, 1) if s2 is not None else (0,)):
            o = i * s1 + (j * s2 if s2 is not None else 0); g = []
            for P in (L, D): u = cs.proj(P + o, n) * k; ok = (u[:, 0] > 5) & (u[:, 1] > 5) & (u[:, 0] < w - 5) & (u[:, 1] < h - 5); g.append(np.log(im[u[ok, 1].astype(int), u[ok, 0].astype(int)] + 2))
            if min(len(g[0]), len(g[1])) >= 2 and len(g[0]) + len(g[1]) >= 6: R.append(((g[0].mean() - g[1].mean()) / (np.concatenate(g).std() + 1e-3), i, j))
    return n, R
bad, maybe, away = [], [], []
with ThreadPoolExecutor(6) as e:
    for n, R in e.map(one, cs.names):
        if R is None: away.append(n); continue
        z = [r[0] for r in R if r[1:] == (0, 0)]
        if not z: print(n, 'too few marks in view: cannot tell'); continue
        m = max(R)
        if m[1:] != (0, 0) and m[0] > z[0] + .15: (bad if m[0] > z[0] + .5 else maybe).append(n); print(f'{n} looks shifted by {m[1:]} steps (score {z[0]:.2f} here, {m[0]:.2f} there)')
away and print('cannot see the marks, not tested:', ','.join(away)); save('shiftcheck.json', dict(suspect=bad, maybe=maybe)); print('suspect:', ','.join(bad) or 'none', '| maybe:', ','.join(maybe) or 'none', '| confirm by eye with audit.py --big --names, then audit.py --drop')
