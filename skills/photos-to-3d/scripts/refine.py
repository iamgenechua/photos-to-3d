"""refine.py [--seeds seeds.json] [--known known.json] [--tiles tiles.json] [--tile MM] [--search 4,3,1.5,1] [--centre a,b] [--loose .25] : finishes what pose_flat.py starts.
Adds the low-angle photos pose_flat cannot match (the only ones that show heights), and tightens all of them together: every pose, one zoom and one distortion per lens.
seeds.json  {"5642":{"DEL":[x,y],"F12":[x,y],...}, ...}  6+ spots read by eye in each missing photo, spread wide (crop.py --photo gives the rulers); 10 px off is fine.
known.json  {"DEL":[X,Y,Z],...}  where those spots are in mm. Or put the position straight into the seed: {"5642":[[x,y,X,Y,Z],...]}
tiles.json  [[X,Y,Z],...]  middle of each patch to match. GIVE THIS when the object has repeats (one tile per key, knob, tooth) with --search under half the gap between them, so no patch can lock onto its neighbour. Without it the flattened faces are cut into a plain grid. On a nearly plain face (white case, bare metal) that grid locks onto shadows: give tiles on real print, screws, corners and specks.
--centre  photos whose lens centre may move (stabilised ultrawide close-ups were up to 100 px off). Needs 20+ matches. Judge it on spots that were not used: it helped two photos and hurt another.
--loose  how far, in mm, a tile may sit from its stated place (uneven key tops). Scale is held by the tile positions."""
import argparse, time
from camlib import *
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from concurrent.futures import ThreadPoolExecutor
A = argparse.ArgumentParser(); [A.add_argument('--' + k) for k in ('seeds', 'known', 'tiles')]; A.add_argument('--tile', type=float); A.add_argument('--search', default=''); A.add_argument('--centre', default=''); A.add_argument('--loose', type=float, default=.25); a = A.parse_args()
t0 = time.time(); cv2.setNumThreads(1); PH, FL = load('photos.json'), load('flats.json'); D = load('cams.json'); C = {n: c for n, c in D['photos'].items() if c.get('ok', True)}; KN = load(a.known) if a.known else {}; free = {n for n in a.centre.split(',') if n}; seeded = {}
save('cams_before_refine.json', D)
lens = {}      # typical zoom and distortion of the photos already solved, per lens
for c in C.values(): lens.setdefault(c['lens'], []).append((c['f'] / c['w'], c['k1']))
for n, P in (load(a.seeds) if a.seeds else {}).items():
    miss = [k for k in P if k not in KN] if isinstance(P, dict) else []
    if miss: sys.exit(f'{n}: no known position for {miss}')
    X = np.array([KN[k] for k in P] if isinstance(P, dict) else [q[2:] for q in P], float); u = np.array(list(P.values()) if isinstance(P, dict) else [q[:2] for q in P], float); lab = list(P) if isinstance(P, dict) else list(range(len(P))); p = PH[n]
    if len(X) < 6: sys.exit(f'{n}: give at least 6 spots')
    fw, k1 = np.median(lens[p['lens']], 0) if p['lens'] in lens else (p['f'] / p['w'], 0.); f = fw * p['w']; Km = np.array([[f, 0, p['w'] / 2], [0, f, p['h'] / 2], [0, 0, 1.]]); dc = np.array([k1, 0, 0, 0.]); best = None; nb = FL[0]; nrm = -np.cross(nb['eu'], nb['ev']); planar = np.linalg.svd(X - X.mean(0))[1][2] < .02 * np.ptp(X)
    for r, t in zip(*cv2.solvePnPGeneric(X, u, Km, dc, flags=cv2.SOLVEPNP_IPPE if planar else cv2.SOLVEPNP_SQPNP)[1:3]):
        r, t = cv2.solvePnPRefineLM(X, u, Km, dc, r, t); R = cv2.Rodrigues(r)[0]; e = np.linalg.norm(cv2.projectPoints(X, r, t, Km, dc)[0][:, 0] - u, axis=1)
        if (not planar or (-R.T @ t.ravel() - X[0]) @ nrm > 0) and (best is None or np.median(e) < best[0]): best = (np.median(e), R, t.ravel(), e)
    if best is None: print(f'seed {n}: no camera in front of the face fits these spots, check them'); continue
    e = best[3]; bad = [f'{l} {v:.0f}px' for l, v in zip(lab, e) if v > 4 * best[0] + 15]; print(f'seed {n}: median miss {best[0]:.0f}px', f'<- recheck {bad}' if bad else ''); seeded[n] = (X, u)
    C[n] = dict(w=p['w'], h=p['h'], f=f, cx=p['w'] / 2, cy=p['h'] / 2, k1=float(k1), k2=0., R=best[1].ravel().tolist(), t=best[2].tolist(), err=0, n=0, ok=True, lens=p['lens'], faces=['seed'])
for c in C.values(): c.setdefault('lens', '?')
# the tiles, each cut from the flattened face that shows it
hp = lambda g, s: (g := np.log(g.astype(np.float32) + 8)) - cv2.GaussianBlur(g, (0, 0), s)
M = []; size = a.tile; ims = {f['name']: cv2.imread(path(f"flat_{f['name']}.png"), 0) for f in FL}
if a.tiles:
    Z = np.array(load(a.tiles), float); gap = np.median(np.sort(np.linalg.norm(Z[:, None] - Z[None], axis=2), 1)[:, 1]); size = size or gap * .63
else: gap = None; size = size or max(FL[0]['w'], FL[0]['h']) / FL[0]['ppu'] / 14; Z = None
srch = [float(v) for v in a.search.split(',')] if a.search else [size * k for k in (.33, .25, .12, .08)]
if gap and srch[0] >= gap / 2: sys.exit(f'--search {srch[0]:.1f} reaches the neighbouring tile ({gap:.1f} away), stay under half')
for f in FL:
    o, eu, ev, s = np.array(f['o']), np.array(f['eu']), np.array(f['ev']), f['ppu']; W, H = f['w'] / s, f['h'] / s; G = Z if Z is not None else np.array([o + x * eu + y * ev for y in np.arange(size * .6, H - size * .55, size * .8) for x in np.arange(size * .6, W - size * .55, size * .8)])
    for X in G:
        x, y, off = (X - o) @ eu, (X - o) @ ev, abs((X - o) @ np.cross(eu, ev)); t = size / 2
        if off > size * .3 or not (t < x < W - t and t < y < H - t): continue
        k = int(t * s); T = cv2.getRectSubPix(ims[f['name']], (2 * k, 2 * k), (x * s - .5, y * s - .5))
        if T.std() > 3 and not any(np.linalg.norm(X - m[0]) < size * .3 for m in M): M.append((X, eu, ev, np.cross(eu, ev), s, T))
if len(M) < 8: sys.exit(f'only {len(M)} usable tiles: too little print or texture here')
KX = np.array([m[0] for m in M]); print(f'{len(M)} tiles of {size:.1f} mm, {len(C)} photos'); IM = {n: photo(n)[..., 1] for n in C}; cs = Cams.__new__(Cams); cs.d = D; cs.unit = 'mm'; cs.p = {n: {**c, 'R': np.array(c['R'], float).reshape(3, 3), 't': np.array(c['t'], float)} for n, c in C.items()}; cs.names = sorted(cs.p)
def observe(X3, r):
    def go(n):
        O = []; c = cs.p[n]; I = cv2.GaussianBlur(IM[n], (0, 0), 1)
        for j, (_, eu, ev, nin, s, T) in enumerate(M):
            X = X3[j]
            if not cs.seen(X, n, 40) or (cs.center(n) - X) @ -nin < 0: continue
            k = T.shape[0] / 2; b = k + r * s; g = (np.arange(int(2 * b)) - int(2 * b) / 2 + .5) / s; gx, gy = np.meshgrid(g, g); P = cs.proj(X + gx[..., None] * eu + gy[..., None] * ev, n).astype(np.float32)
            if ((P < 3) | (P > [c['w'] - 3, c['h'] - 3])).any(): continue
            m = cv2.matchTemplate(hp(cv2.remap(I, P[..., 0], P[..., 1], cv2.INTER_LINEAR), 24), hp(T, 24), cv2.TM_CCOEFF_NORMED); _, v, _, (x, y) = cv2.minMaxLoc(m)
            if v < .55 or not (1 <= x < m.shape[1] - 2 and 1 <= y < m.shape[0] - 2): continue
            q = lambda l, c_, h: .5 * (l - h) / (l - 2 * c_ + h); fx, fy = x + q(m[y, x - 1], v, m[y, x + 1]), y + q(m[y - 1, x], v, m[y + 1, x]); O.append((n, j, *cs.proj(X + (fx - (m.shape[1] - 1) / 2) / s * eu + (fy - (m.shape[0] - 1) / 2) / s * ev, n)))
        return O
    with ThreadPoolExecutor(6) as e: return [o for L in e.map(go, cs.names) for o in L]
def solve(O, X3):
    cnt = {n: sum(o[0] == n for o in O) for n in cs.names}; ns = [n for n in cs.names if cnt[n] >= 6]; ls = sorted({cs.p[n]['lens'] for n in ns}); N, Q = len(ns), len(ls); O = [o for o in O if o[0] in ns]; I = np.array([ns.index(o[0]) for o in O]); J = np.array([o[1] for o in O]); u = np.array([o[2:4] for o in O])
    li = np.array([ls.index(cs.p[n]['lens']) for n in ns]); f0 = np.array([PH[n]['f'] for n in ns]); mid = np.array([[PH[n]['w'] / 2, PH[n]['h'] / 2] for n in ns]); fr = np.array([n in free and cnt[n] >= 20 for n in ns]); g = 6 * N; h = g + 2 * Q; z = h + 2 * N
    per = lambda f: [np.mean([f(n) for n in ns if cs.p[n]['lens'] == l]) for l in ls]; x0 = np.r_[np.array([np.r_[cv2.Rodrigues(cs.p[n]['R'])[0].ravel(), cs.p[n]['t']] for n in ns]).ravel(), per(lambda n: np.log(cs.p[n]['f'] / PH[n]['f'])), per(lambda n: cs.p[n]['k1']), (np.array([[cs.p[n]['cx'], cs.p[n]['cy']] for n in ns]) - mid).ravel() * np.repeat(fr, 2) / 50, X3.ravel()]
    def res(q, raw=False):
        c = q[:g].reshape(N, 6); X = q[z:].reshape(-1, 3); R = np.array([cv2.Rodrigues(v[:3])[0] for v in c]); Y = np.einsum('nij,nj->ni', R[I], X[J]) + c[I, 3:]; W = Y[:, :2] / Y[:, 2:]; e = W * (1 + q[g + Q:h][li][I] * (W ** 2).sum(1))[:, None] * (f0 * np.exp(q[g:g + Q][li]))[I, None] + (mid + q[h:z].reshape(N, 2) * 50)[I] - u
        return e if raw else np.r_[e.ravel() / 3, (X - KX).ravel() / a.loose, q[g:g + Q] / .03, q[g + Q:h] / .05, q[h:z] * np.repeat(np.where(fr, 50 / 80., 1e4), 2)]
    m = len(O) * 2; S = lil_matrix((m + len(KX) * 3 + 2 * Q + 2 * N, len(x0)), dtype=int)
    for i in range(len(O)):
        for r in (2 * i, 2 * i + 1): S[r, 6 * I[i]:6 * I[i] + 6] = 1; S[r, [g + li[I[i]], g + Q + li[I[i]], h + 2 * I[i] + r % 2]] = 1; S[r, z + 3 * J[i]:z + 3 * J[i] + 3] = 1
    for i in range(len(KX) * 3): S[m + i, z + i] = 1
    for i in range(2 * Q + 2 * N): S[m + len(KX) * 3 + i, g + i] = 1
    q = least_squares(res, x0, jac_sparsity=S, loss='soft_l1', x_scale='jac', max_nfev=40).x; e = np.linalg.norm(res(q, True), axis=1); c = q[:g].reshape(N, 6); o = q[h:z].reshape(N, 2) * 50
    cs.p.update({n: {**cs.p[n], 'R': cv2.Rodrigues(c[i, :3])[0], 't': c[i, 3:], 'f': float(f0[i] * np.exp(q[g + li[i]])), 'k1': float(q[g + Q + li[i]]), 'cx': float(mid[i, 0] + o[i, 0]), 'cy': float(mid[i, 1] + o[i, 1]), 'err': round(float(np.median(e[I == i])), 2), 'max': round(float(np.percentile(e[I == i], 95)), 1), 'n': int((I == i).sum())} for i, n in enumerate(ns)}); gone = set(cs.names) - set(ns); solved[:] = ns
    print(f'  {N} photos, {len(O)} matches, median miss {np.median(e):.2f}px', {l: f'zoom {np.exp(q[g + i]):.3f} distortion {q[g + Q + i]:.3f}' for i, l in enumerate(ls)}, f'too few matches: {sorted(gone)}' if gone else ''); return q[z:].reshape(-1, 3)
X3 = KX.copy(); solved = []      # a photo with too few matches keeps its pose and gets another go next round
for r in srch: X3 = solve(observe(X3, r), X3)
cs.names = solved; out = {n: {**c, 'ok': False} for n, c in D['photos'].items() if n not in solved}; lost = sorted(set(cs.p) - set(solved)); lost and print('LEFT OUT, too few matches:', lost)
for n in cs.names:
    c = cs.p[n]; why = 'miss is 0.0, a collapse' if c['err'] < .02 else f"miss {c['err']}px" if c['err'] > 6 else f"only {c['n']} matches" if c['n'] < 10 else ''
    note = f'<- LEFT OUT: {why}' if why else f"<- one side is {c['max']}px off, do not measure from it" if c['max'] > 12 else ''; out[n] = {**c, 'ok': not why, 'R': c['R'].ravel().tolist(), 't': c['t'].tolist()}
    if n in seeded and not why: d = np.linalg.norm(cs.proj(seeded[n][0], n) - seeded[n][1], axis=1); note += f' (your clicks: median {np.median(d):.0f}px, worst {d.max():.0f}px)'
    print(f"  {n} miss {c['err']}px matches {c['n']}", ((f"centre moved {c['cx'] - c['w'] / 2:.0f},{c['cy'] - c['h'] / 2:.0f} " if c['n'] >= 20 else 'CENTRE NOT SOLVED, under 20 matches: do not measure from this photo ') if n in free else '') + note)
drift = sorted({f"{c['lens']} x{c['f'] / PH[n]['f']:.2f}" for n, c in out.items() if c.get('ok') and n in PH and abs(c['f'] / PH[n]['f'] - 1) > .08}); drift and print('ZOOM DRIFTED more than 8% from what the camera recorded:', drift, '- the tiles are matching shadows or grain, or the known sizes are wrong. Do not use this result')
save('cams.json', {**D, 'photos': dict(sorted(out.items()))}); save('tiles3d.json', X3.round(3).tolist()); dz = (X3 - KX); print(f"{sum(c['ok'] for c in out.values())} trusted in {time.time() - t0:.0f}s. Tiles moved: median {np.median(np.linalg.norm(dz, axis=1)):.2f} mm, most {np.linalg.norm(dz, axis=1).max():.2f} (at the --loose limit in many places means the known positions are wrong). Previous cameras: cams_before_refine.json. Now audit.py, shiftcheck.py")
