"""points.py picks.json [--frame A,B,C --dist A,B,mm] : named spots clicked in several photos -> 3D positions, with the miss per photo.
picks.json  {"left strap lug": {"5171":[x,y], "5180":[x,y], ...}, ...}  pixels of photos/<name>.jpg. Two photos is the minimum, 3-6 from different angles is trustworthy.
--frame  origin A, +x towards B, +y on the side of C (z = x cross y); --dist  the real distance between two of the picks, sets millimetres.
With either, cams.json is moved to that frame and the scan is rewritten as scan_frame.glb. Do this once, before measuring anything."""
import argparse
from camlib import *
A = argparse.ArgumentParser(); A.add_argument('picks'); A.add_argument('--frame'); A.add_argument('--dist'); a = A.parse_args(); cs = Cams(); PK = load(a.picks); X = {}
for k, v in PK.items():
    v = {n: u for n, u in v.items() if n in cs}
    if len(v) < 2: print(f'{k}: needs two solved photos'); continue
    L = [cs.ray(np.array(u, float), n) for n, u in v.items()]; w = np.ones(len(L))
    for _ in range(12):
        P = [np.eye(3) - np.outer(d, d) for _, d in L]; x = np.linalg.solve(sum(q * p for q, p in zip(w, P)), sum(q * p @ C for q, p, (C, _) in zip(w, P, L))); e = np.array([np.linalg.norm(cs.proj(x, n) - u) for n, u in v.items()]); w = 1 / (1 + (e / (np.median(e) * 2 + 2)) ** 2)
    ang = max(np.degrees(np.arccos(np.clip(p[1] @ q[1], -1, 1))) for p in L for q in L); X[k] = x; print(f'{k}: {x.round(4)}  miss px', {n: round(float(q), 1) for n, q in zip(v, e)}, f'spread {ang:.0f} deg', '<- narrow, depth is a guess' if ang < 12 else '')
save('points.json', {k: x.tolist() for k, x in X.items()})
if len(X) > 1 and not a.frame:
    ks = list(X); print('distances', {f'{p}-{q}': round(float(np.linalg.norm(X[p] - X[q])), 4) for i, p in enumerate(ks) for q in ks[i + 1:]} if len(ks) < 7 else '(many)')
if a.frame or a.dist:
    s = 1.; R = np.eye(3); o = np.zeros(3)
    if a.dist: p, q, mm = a.dist.split(','); s = float(mm) / np.linalg.norm(X[p] - X[q])
    if a.frame: p, q, r = a.frame.split(','); o = X[p]; x = X[q] - o; x /= np.linalg.norm(x); y = X[r] - o; y -= x * (y @ x); y /= np.linalg.norm(y); R = np.array([x, y, np.cross(x, y)])
    for c in cs.p.values(): c['t'] = s * (c['t'] + c['R'] @ o); c['R'] = c['R'] @ R.T
    if a.dist: cs.d['unit'] = 'mm'
    T = np.eye(4); T[:3, :3] = s * R; T[:3, 3] = -s * R @ o
    if cs.d.get('scan'):
        import trimesh; g = trimesh.load(path(cs.d['scan']), process=False); g = g.to_geometry() if hasattr(g, 'to_geometry') else g; g.apply_transform(T); g.export(path('scan_frame.glb')); cs.d['scan'] = 'scan_frame.glb'; print('scan in the new frame spans', np.ptp(g.vertices, 0).round(2))
    cs.write(); save('points.json', {k: (T[:3, :3] @ x + T[:3, 3]).tolist() for k, x in X.items()}); print('frame set, unit', cs.d['unit'], '; positions now', {k: (T[:3, :3] @ x + T[:3, 3]).round(2).tolist() for k, x in X.items()})
