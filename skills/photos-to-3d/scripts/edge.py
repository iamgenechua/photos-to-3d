"""edge.py edges.json [--range 2] : finds long straight edges (case, frame, lid, seam) by itself in every photo that sees them -> where each really runs. Use it instead of clicking: hand clicks on a soft edge are 0.5 to 1 mm off and look fine, and a wrong case size makes good cameras look wrong.
edges.json  {"back top":{"from":[0,127,0],"to":[320,127,0],"search":[0,1,0],"face":[0,0,1]}, ...}   from, to = roughly where it runs (within --range). search = the direction it may be off in. face = which way the surface beside it looks, so photos from behind are left out (optional).
"sign": 1 or -1 when two edges lie close together: 1 = it gets lighter in the search direction. Leave some length off the ends where corners are round.
Prints how far it moved, how many photos agree, and the corrected line. Use only the sure ones. Run it once per direction (search across, then search up) for an edge that is off both ways, photos from above for the first and low ones for the second."""
import argparse
from camlib import *
from concurrent.futures import ThreadPoolExecutor
A = argparse.ArgumentParser(); A.add_argument('edges'); A.add_argument('--range', type=float, default=2.); A.add_argument('--names', default=''); a = A.parse_args(); cs = Cams(); G = {}; cv2.setNumThreads(1); ns = [n for n in (a.names.split(',') if a.names else cs.names) if n in cs]
def gray(n): return np.log(cv2.GaussianBlur(cv2.cvtColor(photo(n), cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.2) + 8)
with ThreadPoolExecutor(6) as e: G = dict(zip(ns, e.map(gray, ns)))
off = np.linspace(-a.range, a.range, 161); out = {}
for name, q in load(a.edges).items():
    p0, p1, d = (np.array(q[k], float) for k in ('from', 'to', 'search')); d /= np.linalg.norm(d); P = p0 + np.linspace(0, 1, 40)[:, None] * (p1 - p0); face = np.array(q['face'], float) / np.linalg.norm(q['face']) if 'face' in q else None; R = []; weak = 0; T = np.zeros(len(off))
    for n in ns:
        v = cs.center(n) - P; v /= np.linalg.norm(v, axis=1)[:, None]; s = cs.seen(P, n) & ((v @ face > .15) if face is not None else True)
        if s.sum() < 12: continue
        u = cs.proj((P[s][:, None] + off[None, :, None] * d).reshape(-1, 3), n).astype(np.float32).reshape(s.sum(), -1, 2); px = np.linalg.norm(u[:, -1] - u[:, 0], axis=1).mean() / (2 * a.range)      # pixels per unit across the edge
        if px < 3: continue      # this photo looks along the search direction and cannot tell
        g = np.gradient(cv2.remap(G[n], u[..., 0], u[..., 1], cv2.INTER_LINEAR), axis=1); g = g * q['sign'] if 'sign' in q else np.abs(np.median(g, 0))[None]; g = np.maximum(np.median(g, 0), 0); k = int(g.argmax())
        if g[k] < 4 * np.median(g) + 1e-4 or not 2 < k < len(off) - 3: weak += 1; continue
        R.append((n, float(off[k]), px)); T += g / g[k]
    if len(R) < 3: print(f'{name:18s} NO ANSWER: a clear edge in only {len(R)} photos ({weak} unclear). Wider --range, or it is not where you think'); continue
    m = float(off[cv2.GaussianBlur(T[None], (0, 0), 1.5)[0].argmax()]); near = [v for _, v, _ in R if abs(v - m) <= .1 * a.range]; b0, b1 = p0 + m * d, p1 + m * d; ok = len(near) >= max(3, .4 * len(R)); sp = float(np.std(near)) if near else 9.      # the place most photos vote for: a shadow or second edge pulls single photos off, not the vote
    out[name] = {'from': b0.round(3).tolist(), 'to': b1.round(3).tolist(), 'moved': round(m, 3), 'spread': round(sp, 3), 'photos': len(near), 'sure': ok}; print(f'{name:18s} moved {m:+.2f}, {len(near)} of {len(R)} photos agree (within {sp:.2f}) -> {b0.round(2).tolist()} to {b1.round(2).tolist()}', '' if ok else '<- NOT SURE: the photos do not agree. Two edges in range (use "sign" or a smaller --range), or no edge here')
save('edges_found.json', out)
