"""lines.py edges.json : long straight edges (case, frame, box) clicked in several photos -> where they run, with the miss per click. Far more exact than corners, which are rounded and have no real point to click.
edges.json  {"back top edge":{"axis":"x","clicks":[["5649",[1800,2897]],["5663",[1122,2390]], ...]}, ...}   axis = the direction the edge runs. Click anywhere along it, 3+ photos from different heights.
Prints the other two coordinates. Clicks are pixels of photos/<name>.jpg (crop.py --photo gives rulers)."""
import sys
from camlib import *
from scipy.optimize import least_squares
cs = Cams(); out = {}
for name, e in load(sys.argv[1]).items():
    ax = 'xyz'.index(e['axis']); o = [i for i in range(3) if i != ax]; L = [(n, np.array(u, float), *cs.ray(np.array(u, float), n)) for n, u in e['clicks'] if n in cs]
    if len({l[0] for l in L}) < 2: print(f'{name}: needs clicks in two solved photos'); continue
    d = np.eye(3)[ax]; P = np.array([l[2] for l in L]); V = np.array([l[3] for l in L]); N = np.stack([-V[:, o[1]], V[:, o[0]]], 1); N /= np.linalg.norm(N, axis=1)[:, None]; x0 = np.linalg.lstsq(N, (N * P[:, o]).sum(1), rcond=None)[0]     # rays seen end-on along the edge
    def near(q, C, v): W = np.zeros(3); W[o] = q; w = C - W; b = d @ v; return W + d * ((w @ d - b * (w @ v)) / max(1e-9, 1 - b * b))
    f = lambda q: np.concatenate([cs.proj(near(q, C, v), n) - u for n, u, C, v in L]); s = least_squares(f, x0, loss='soft_l1', f_scale=4); r = np.linalg.norm(s.fun.reshape(-1, 2), axis=1); a = np.degrees(np.arctan2(N[:, 1], N[:, 0])) % 180; a = np.abs(a[:, None] - a); sp = np.minimum(a, 180 - a).max()
    if sp < 4: print(f'{name:18s} NO ANSWER: the photos all look along the same slant ({sp:.0f} deg apart). Add one from higher or lower'); continue
    out[name] = {'xyz'[i]: round(float(v), 3) for i, v in zip(o, s.x)}; print(f'{name:18s}', out[name], 'miss px', [f'{l[0]}:{q:.0f}' for l, q in zip(L, r)], f'spread {sp:.0f} deg', '<- narrow, depth is a guess' if sp < 12 else '', '<- one click disagrees: the click or that camera is wrong' if r.max() > 10 and r.max() > 4 * np.median(r) else '')
save('lines.json', out)
