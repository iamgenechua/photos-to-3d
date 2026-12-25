"""pose_flat.py faces.json : camera poses from flat faces, no scan needed (books, cards, boxes, panels, keyboards).
faces.json  [{"name":"front","photo":"5716","px":[[x,y],...],"xyz":[[X,Y,Z],...]}, ...]   four or more spots on one flat face, clicked in one sharp square-on photo, with their real positions in mm.
  Corners are the easy choice. When no photo shows the whole face use any spots whose place you know (letter centres on a 19.05 mm key grid, screw holes), 8 or more, and several entries for one face.
  Optional "rect":[[X,Y,Z]*4] = the area to flatten when it should differ from the area the spots cover.
All faces share one object frame, so this also sets frame and scale (skip points.py --frame/--dist). Every photo is matched to the flattened faces (SIFT), then one zoom and one distortion per lens is solved over all photos.
Writes cams.json in mm, flat_<name>.png and flats.json (for refine.py). Low-angle photos usually fail here: carry on with refine.py."""
import sys, time
from camlib import *
from scipy.optimize import least_squares
from concurrent.futures import ThreadPoolExecutor
FA = json.load(open(sys.argv[1])); PH = load('photos.json'); t0 = time.time(); cv2.setNumThreads(1)
sift = lambda im, n: cv2.SIFT_create(n, contrastThreshold=.012).detectAndCompute(cv2.createCLAHE(3, (12, 12)).apply(im), None)
root = lambda d: np.sqrt(d / np.maximum(d.sum(1, keepdims=True), 1e-9))
K = lambda p: np.array([[p['f'], 0, p['w'] / 2], [0, p['f'], p['h'] / 2], [0, 0, 1.]])
def flat(a):
    X, u = np.array(a['xyz'], float), np.array(a['px'], float); m = X.mean(0); nrm = np.linalg.svd(X - m)[2][2]; off = np.abs((X - m) @ nrm).max()
    if len(X) < 4 or off > .02 * np.ptp(X, 0).max(): sys.exit(f"{a['name']}: needs 4+ spots on one flat plane (furthest off it: {off:.2f})")
    e = np.eye(3) - np.outer(nrm, nrm); L = np.linalg.norm(e, axis=1); eu = e[int(np.argmax(L > .7))]; eu /= np.linalg.norm(eu); ev = np.cross(nrm, eu); q = np.c_[(X - m) @ eu, (X - m) @ ev]
    H = cv2.findHomography(q, u, 0)[0]
    if np.linalg.det(H / H[2, 2]) < 0: ev = -ev; q[:, 1] *= -1; H = H @ np.diag([1, -1, 1.])      # u right, v down as seen from the printed side
    miss = np.linalg.norm(cv2.perspectiveTransform(q[None], H)[0] - u, axis=1)
    if len(X) > 4: print(f"{a['name']}: clicks miss by {np.median(miss):.1f}px, worst #{miss.argmax()} {miss.max():.1f}px", '<- recheck that one' if miss.max() > 4 * np.median(miss) + 6 else '')
    r = np.array(a['rect'], float) if 'rect' in a else X; b = np.c_[(r - m) @ eu, (r - m) @ ev]; lo, hi = b.min(0), b.max(0); w, h = hi - lo; s = min(12., 3000 / max(w, h)); W, h_ = int(w * s), int(h * s)
    M = np.diag([s, s, 1.]) @ np.array([[1, 0, -lo[0]], [0, 1, -lo[1]], [0, 0, 1.]]) @ np.linalg.inv(H); im = cv2.warpPerspective(photo(a['photo']), M, (W, h_), flags=cv2.INTER_AREA); cv2.imwrite(path(f"flat_{a['name']}.png"), im)
    o = m + lo[0] * eu + lo[1] * ev; k, d = sift(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 12000); g = np.array([p.pt for p in k]) / s
    return dict(name=a['name'], photo=a['photo'], o=o.tolist(), eu=eu.tolist(), ev=ev.tolist(), ppu=s, w=W, h=h_), o + g[:, :1] * eu + g[:, 1:] * ev, g, root(d), -np.cross(eu, ev), o
FL = [flat(a) for a in FA]; save('flats.json', [f[0] for f in FL]); print('flattened', {f[0]['name']: len(f[1]) for f in FL})
def one(n):
    p = PH[n]; k, d = sift(cv2.resize(cv2.cvtColor(photo(n), cv2.COLOR_BGR2GRAY), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), 9000)
    if d is None: return n, None
    u = np.array([q.pt for q in k]) * 2 + .5; d = root(d); A = []; diag = np.hypot(p['w'], p['h'])
    for j, (_, X, q, D, _, _) in enumerate(FL):
        m = cv2.BFMatcher().knnMatch(D, d, k=2); m = sorted((a for a, b in m if a.distance < .8 * b.distance), key=lambda a: a.distance); seen = set(); m = [a for a in m if not (a.trainIdx in seen or seen.add(a.trainIdx))]     # one map point per photo point: many-to-one is how a solve collapses onto one spot
        if len(m) < 12: continue
        a, b = np.array([x.queryIdx for x in m]), np.array([x.trainIdx for x in m]); H, inl = cv2.findHomography(q[a], u[b], cv2.RANSAC, 12, maxIters=20000, confidence=.9999)   # plain RANSAC: the MAGSAC version returned junk on low-inlier matches
        if H is None: continue
        g = inl.ravel() > 0; sp = lambda P: np.sqrt(np.linalg.eigvalsh(np.cov(P.T)))      # spread along the narrow and the wide direction
        if g.sum() < 12 or sp(q[a[g]])[1] < .04 * np.linalg.norm(np.ptp(q, 0)) or sp(u[b[g]])[1] < .03 * diag or sp(u[b[g]])[0] < .008 * diag: continue       # must spread on the map AND in the photo
        A.append((j, X[a[g]], u[b[g]]))
    if not A: return n, None
    j, X0, U0 = max(A, key=lambda x: len(x[1])); best = None; _, rs, ts, _ = cv2.solvePnPGeneric(X0.copy(), U0.copy(), K(p), None, flags=cv2.SOLVEPNP_IPPE)
    for r, t in zip(rs, ts):
        r, t = cv2.solvePnPRefineLM(X0, U0, K(p), None, r.copy(), t.copy()); C = -cv2.Rodrigues(r)[0].T @ t.ravel(); e = np.linalg.norm(cv2.projectPoints(X0, r, t, K(p), None)[0][:, 0] - U0, axis=1)
        if (C - FL[j][5]) @ FL[j][4] > 0 and (best is None or np.median(e) < best[0]): best = (np.median(e), r, t)     # camera must be in front of the printed side
    if best is None: return n, None
    _, r, t = best; XX, UU, used = X0, U0, [FL[j][0]['name']]
    for i, X, U in A:
        if i != j and np.median(np.linalg.norm(cv2.projectPoints(X, r, t, K(p), None)[0][:, 0] - U, axis=1)) < 60: XX, UU = np.r_[XX, X], np.r_[UU, U]; used.append(FL[i][0]['name'])
    return n, (r.ravel(), t.ravel(), XX, UU, used)
with ThreadPoolExecutor(6) as e: S = dict(e.map(one, sorted(PH)))
def pose(n, x0, lf, k1):
    """best pose for one photo with the lens held; returns residual vectors too"""
    p = PH[n]; X, U = S[n][2:4]; f = p['f'] * np.exp(lf)
    def f_(q): Y = X @ cv2.Rodrigues(q[:3])[0].T + q[3:]; Q = Y[:, :2] / Y[:, 2:]; return ((Q * (1 + k1 * (Q ** 2).sum(1))[:, None] * f + [p['w'] / 2, p['h'] / 2]) - U).ravel()
    s = least_squares(f_, x0, loss='soft_l1', f_scale=3, x_scale=np.r_[[.01] * 3, [1] * 3], max_nfev=30); return s.x, f_(s.x).reshape(-1, 2), s.cost
G = [n for n in S if S[n]]; x = {n: np.r_[S[n][0], S[n][1]] for n in G}; LZ = {}
for l in sorted({PH[n]['lens'] for n in G}):
    # one lens for all photos taken with it, tried against each other: a single square-on photo cannot tell zoom from distance, many tilted ones can
    N = [n for n in G if PH[n]['lens'] == l and len(S[n][2]) >= 40]; q = np.zeros(2)
    if len(N) >= 4:
        def cost(q):
            with ThreadPoolExecutor(6) as e: return np.array([np.sqrt(min(c / len(S[n][2]), 40)) for n, (_, _, c) in zip(N, e.map(lambda n: pose(n, x[n], *q), N))])
        q = min(((cost((a, b)).sum() + (a / .1) ** 2 + (b / .3) ** 2, a, b) for a in np.linspace(-.08, .08, 9) for b in (-.05, 0., .05, .1)))[1:]
        for h in ((.01, .025), (.005, .0125)): q = min(((cost((a, b)).sum() + (a / .1) ** 2 + (b / .3) ** 2, a, b) for a in q[0] + np.array([-1, 0, 1]) * h[0] for b in q[1] + np.array([-1, 0, 1]) * h[1]))[1:]
    LZ[l] = tuple(map(float, q)); print(f'lens {l}: zoom {np.exp(q[0]):.3f} of EXIF, distortion {q[1]:.3f} from {len(N)} photos', '<- held to EXIF, too few photos' if len(N) < 4 else '<- AT THE LIMIT, something is wrong' if abs(q[0]) >= .08 else '')
out = {}
for n in sorted(PH):
    if n not in x: print(f'  {n} NOT PLACED'); continue
    p = PH[n]; lf, k1 = LZ[p['lens']]; q, e, _ = pose(n, x[n], lf, k1); m = np.linalg.norm(e, axis=1); g = m < 12; med = float(np.median(m)); U = S[n][3][g]; ng = int(g.sum())
    why = 'miss is 0.0, a collapse' if med < .05 else f'miss {med:.0f}px' if med > 6 else f'only {ng} good points' if ng < 30 else f'only {g.mean():.0%} of points agree' if g.mean() < .6 else ''
    out[n] = dict(w=p['w'], h=p['h'], f=p['f'] * float(np.exp(lf)), cx=p['w'] / 2, cy=p['h'] / 2, k1=k1, k2=0., R=cv2.Rodrigues(q[:3])[0].ravel().tolist(), t=q[3:].tolist(), err=round(med, 2), n=ng, ok=not why, faces=S[n][4], lens=p['lens'])
    print(f"  {n} miss {med:.2f}px points {ng} {'+'.join(S[n][4])}", f'<- LEFT OUT: {why}' if why else '')
save('cams.json', dict(unit='mm', photos=out)); print(f"{sum(c['ok'] for c in out.values())}/{len(PH)} trusted in {time.time() - t0:.0f}s. Not proof: audit.py next, shiftcheck.py if anything repeats, refine.py for the rest")
