"""cams_from_scan.py <scanBase> : <scanBase>.usdz + <scanBase>.poses.json -> <scanBase>.glb + cams.json with real focal lengths and tightened poses.
Apple gives poses but no focal length, and its mesh can sit shifted from its poses. So: one shared shift + focal per lens from the masks,
then per photo the scan's own texture is rendered and lined up with the photo by optical flow, and the camera re-solved (4 rounds)."""
import sys, subprocess, shutil, time, os
from camlib import *
from concurrent.futures import ProcessPoolExecutor
from scipy.optimize import least_squares
B = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__)); LONG = 1600; S = np.diag([1., -1, -1])
def rot(q): x, y, z, w = np.array(q) / np.linalg.norm(q); return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
if not os.path.exists(path(B + '.glb')):
    bl = shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'; subprocess.run([bl, '-b', '--python-exit-code', '1', '--python', HERE + '/toglb.py', '--', path(B + '.usdz'), path(B + '.glb')], check=True, capture_output=True)
V, F, UV, T = mesh(B + '.glb'); PO = load(B + '.poses.json'); PH = load('photos.json'); names = [n for n in sorted(PO) if n in PH]
def prep(n): R = S @ rot(PO[n][3:]).T; return R, -R @ np.array(PO[n][:3])
def flow(a):
    n, R, t, f = a; cv2.setNumThreads(1); p = PH[n]; k = LONG / max(p['w'], p['h']); W, H = round(p['w'] * k), round(p['h'] * k); f *= k; ph = cv2.resize(photo(n), (W, H), interpolation=cv2.INTER_AREA); m = maskof(n, (W, H)); m = np.ones((H, W), bool) if m is None else m
    K = lambda f: np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1.]]); out = None
    for it in range(4):
        X = V @ R.T + t; uv = np.c_[f * X[:, 0] / X[:, 2] + W / 2, f * X[:, 1] / X[:, 2] + H / 2]; D, I, Bc = rast(uv, X[:, 2], F, W, H); ok = I >= 0; both = ok & m
        if both.sum() < 2000: return n, None
        tu = (UV[F[I[ok]]] * Bc[ok][..., None]).sum(1); th, tw = T.shape[:2]; r = np.full((H, W, 3), 128, np.uint8); r[ok] = T[np.clip(((1 - tu[:, 1]) * th).astype(int), 0, th - 1), np.clip((tu[:, 0] * tw).astype(int), 0, tw - 1)][:, ::-1]
        a_ = ph.copy(); a_[~both] = 128; r[~both] = 128; cl = cv2.createCLAHE(3, (8, 8)); ga, gr = [cl.apply(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)) for x in (a_, r)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); fl, bk = d.calc(gr, ga, None), d.calc(ga, gr, None)
        yy, xx = [q.ravel() for q in np.mgrid[6:H - 6:6, 6:W - 6:6]]; g = cv2.erode(both.astype(np.uint8), np.ones((15, 15)))[yy, xx] > 0; yy, xx = yy[g], xx[g]; v = fl[yy, xx]; bb = bk[np.clip((yy + v[:, 1]).astype(int), 0, H - 1), np.clip((xx + v[:, 0]).astype(int), 0, W - 1)]; g = np.hypot(*(v + bb).T) < 1; yy, xx, v = yy[g], xx[g], v[g]
        if len(yy) < 150: return n, None
        X3 = (V[F[I[yy, xx]]] * Bc[yy, xx][..., None]).sum(1); x2 = np.c_[xx + .5, yy + .5] + v.astype(float); best = None
        for ff in ([f] if it == 0 else f * np.linspace(.97, 1.03, 13)):
            try: o, rv, tv, inl = cv2.solvePnPRansac(X3, x2, K(ff), None, cv2.Rodrigues(R)[0], t.copy().reshape(3, 1), True, 300, 3., .999)
            except cv2.error: continue
            if not o or inl is None or len(inl) < 30: continue
            inl = inl[:, 0]; rv, tv = cv2.solvePnPRefineLM(X3[inl], x2[inl], K(ff), None, rv, tv); e = np.linalg.norm(cv2.projectPoints(X3, rv, tv, K(ff), None)[0][:, 0] - x2, axis=1); s = np.minimum(e, 4).mean()
            if best is None or s < best[0]: best = (s, ff, cv2.Rodrigues(rv)[0], tv[:, 0], float(np.median(e)), len(yy))
        if best is None: return n, None
        _, f, R, t, me, cnt = best
    return n, (R, t, f / k, me / k, cnt)
if __name__ == '__main__':
    t0 = time.time(); lens = sorted({PH[n]['lens'] for n in names}); box = {}
    for n in names:
        m = maskof(n)
        if m is None: continue
        y, x = np.nonzero(m); lo, hi = np.percentile(x, [.2, 99.8]), np.percentile(y, [.2, 99.8]); W, H = PH[n]['w'], PH[n]['h']
        if lo[0] > 8 and hi[0] > 8 and lo[1] < W - 8 and hi[1] < H - 8: box[n] = np.r_[lo, hi]     # only photos with the whole object in frame
    use = sorted(box)[::max(1, len(box) // 40)]; v = V[np.random.default_rng(0).choice(len(V), min(6000, len(V)), False)]; pr = {n: prep(n) for n in names}
    def resid(q):
        o = []
        for n in use:
            R, t = pr[n]; X = (v + q[:3]) @ R.T + t; f = PH[n]['f'] * np.exp(q[3 + lens.index(PH[n]['lens'])]); u = X[:, :2] / X[:, 2:] * f + [PH[n]['w'] / 2, PH[n]['h'] / 2]; o.append((np.r_[np.percentile(u[:, 0], [.2, 99.8]), np.percentile(u[:, 1], [.2, 99.8])] - box[n]) / max(PH[n]['w'], PH[n]['h']) * 1000)
        return np.concatenate(o + [q[3:] * 300])
    q = np.zeros(3 + len(lens))
    if len(use) >= 4:
        # start: the point where the sight lines through the mask centres meet, against the middle of the mesh. From zero the fit can fall into a wrong focal length.
        L = []
        for n in use: R, t = pr[n]; b = box[n]; d = np.array([((b[0] + b[1]) / 2 - PH[n]['w'] / 2) / PH[n]['f'], ((b[2] + b[3]) / 2 - PH[n]['h'] / 2) / PH[n]['f'], 1.]) @ R; d /= np.linalg.norm(d); L.append((np.eye(3) - np.outer(d, d), -R.T @ t))
        q[:3] = np.linalg.solve(sum(P for P, _ in L), sum(P @ C for P, C in L)) - (V.min(0) + V.max(0)) / 2
        q = least_squares(resid, q, loss='soft_l1', f_scale=5, x_scale=np.r_[[np.ptp(V, 0).max() * .05] * 3, [.05] * len(lens)]).x
    print(f'{len(use)} whole-object photos: mesh shift {q[:3].round(4)}, focal against EXIF', {l: round(float(np.exp(q[3 + k])), 3) for k, l in enumerate(lens)}, f'outline miss {np.median(np.abs(resid(q)[:4 * len(use)])):.1f} per mille' if use else '')
    if use and np.abs(q[3:]).max() > .08: print('WARNING focal more than 8% from EXIF: do not trust this solve. Usual cause: the scan is two half-objects fused (run views.py) and is bigger than the masks')
    J = [(n, pr[n][0], pr[n][1] + pr[n][0] @ q[:3], PH[n]['f'] * float(np.exp(q[3 + lens.index(PH[n]['lens'])]))) for n in names]
    with ProcessPoolExecutor(8) as e: R_ = dict(e.map(flow, J))
    out = {}
    for n, R, t, f in J:
        r = R_[n]; p = PH[n]; o = r or (R, t, f, -1, 0); out[n] = dict(w=p['w'], h=p['h'], f=float(o[2]), cx=p['w'] / 2, cy=p['h'] / 2, k1=0., k2=0., R=o[0].ravel().tolist(), t=o[1].tolist(), err=round(o[3], 2), n=o[4], ok=bool(r), lens=p['lens'])
    save('cams.json', dict(unit='scan', scan=B + '.glb', photos=out)); e = [c['err'] for c in out.values() if c['ok']]
    print(f'{len(e)}/{len(names)} tightened, median miss {np.median(e or [np.nan]):.2f} px full size, worst', sorted(((c['err'], n) for n, c in out.items() if c['ok']), reverse=True)[:6], 'failed', [n for n, c in out.items() if not c['ok']], f'{time.time() - t0:.0f}s'); print('Next: views.py', B + '.glb', 'then audit.py', B + '.glb')
