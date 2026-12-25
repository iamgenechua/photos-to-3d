"""Shared camera format and helpers. Every script reads and writes <project>/cams.json.

cams.json  {"unit":"scan"|"mm", "photos":{name:{w,h,f,cx,cy,k1,k2,R:[9],t:[3],err,n,ok,lens}}}
World to camera: Xc = R X + t, OpenCV axes (x right, y down, z forward), pixels of photos/<name>.jpg (upright, full size).
Set the project folder with P3D=<folder> or run from inside it.
"""
import ctypes, json, os, sys
import cv2, numpy as np
ROOT = os.path.abspath(os.environ.get('P3D', '.')); HOME = os.environ.get('PHOTO3D_HOME', os.path.expanduser('~/.cache/photos-to-3d'))
def path(*a): return os.path.join(ROOT, *a)
def load(p): return json.load(open(path(p)))
def save(p, o):
    # write aside then swap, so a parallel or interrupted run never leaves half a file
    q = path(p) + f'.{os.getpid()}.tmp'; json.dump(o, open(q, 'w'), indent=1); os.replace(q, path(p))
def photo(n, scale=1.0):
    im = cv2.imread(path('photos', n + '.jpg'), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    if im is None: sys.exit(f'no photo {n} in {path("photos")}')
    return im if scale == 1 else cv2.resize(im, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
def maskof(n, wh=None):
    if not os.path.exists(path('masks', n + '.png')): return None
    m = cv2.imread(path('masks', n + '.png'), 0)
    return (cv2.resize(m, wh) if wh else m) > 128

class Cams:
    def __init__(s, file='cams.json', every=False):
        s.d = load(file); s.unit = s.d.get('unit', '?'); s.p = {}
        for n, c in s.d['photos'].items():
            if c.get('ok', True) or every: s.p[n] = {**c, 'R': np.array(c['R'], float).reshape(3, 3), 't': np.array(c['t'], float)}
        s.names = sorted(s.p)
    def __contains__(s, n): return n in s.p
    def proj(s, X, n, depth=False):
        """3D points (...,3) to photo pixels (...,2). Written out by hand: cv2.projectPoints builds a Jacobian and eats gigabytes on dense grids."""
        c = s.p[n]; Y = np.asarray(X, float) @ c['R'].T + c['t']; z = np.where(np.abs(Y[..., 2:]) < 1e-9, 1e-9, Y[..., 2:]); q = Y[..., :2] / z
        r = np.minimum((q ** 2).sum(-1), .9)      # clamp: the lens polynomial folds back on itself outside the picture
        u = q * ((1 + c['k1'] * r + c['k2'] * r * r) * c['f'])[..., None] + [c['cx'], c['cy']]; u = np.where(Y[..., 2:] > 0, u, -1e6)
        return (u, Y[..., 2]) if depth else u
    def center(s, n): c = s.p[n]; return -c['R'].T @ c['t']
    def ray(s, u, n):
        """photo pixels to (camera centre, unit directions)"""
        c = s.p[n]; e = (np.asarray(u, float) - [c['cx'], c['cy']]) / c['f']; q = e.copy()
        for _ in range(8): r = (q ** 2).sum(-1); q = e / (1 + c['k1'] * r + c['k2'] * r * r)[..., None]
        v = np.concatenate([q, np.ones(q.shape[:-1] + (1,))], -1) @ c['R']; return s.center(n), v / np.linalg.norm(v, axis=-1, keepdims=True)
    def onplane(s, u, n, o, normal):
        C, v = s.ray(u, n); k = ((np.asarray(o) - C) @ normal) / (v @ normal); return C + k[..., None] * v
    def seen(s, X, n, margin=3): c = s.p[n]; u = s.proj(X, n); return (u[..., 0] > margin) & (u[..., 1] > margin) & (u[..., 0] < c['w'] - margin) & (u[..., 1] < c['h'] - margin)
    def write(s, file='cams.json'):
        o = dict(s.d['photos'])
        for n, c in s.p.items(): o[n] = {**c, 'R': c['R'].ravel().tolist(), 't': c['t'].tolist()}
        save(file, {**s.d, 'photos': o})

_l = None
def rast(uv, z, F, W, H):
    """z-buffer: pixel xy + depth per vertex, faces -> depth, face id (-1 empty), barycentric"""
    global _l
    if _l is None: _l = ctypes.CDLL(HOME + '/bin/rast.so')
    P = np.c_[uv, z].astype(np.float64).copy(order='C'); F = np.ascontiguousarray(F, dtype=np.int32); D = np.empty((H, W), np.float32); I = np.empty((H, W), np.int32); B = np.empty((H, W, 3), np.float32)
    p = lambda a: a.ctypes.data_as(ctypes.c_void_p); _l.rast(p(P), p(F), len(F), W, H, p(D), p(I), p(B)); return D, I, B
def mesh(file):
    """glb/obj/ply -> V, F, UV or None, texture RGB or None, with every node transform applied"""
    import trimesh
    g = trimesh.load(path(file), process=False); g = g.to_geometry() if hasattr(g, 'to_geometry') else g
    v = getattr(g, 'visual', None); uv = getattr(v, 'uv', None); m = getattr(v, 'material', None); t = getattr(m, 'baseColorTexture', None) or getattr(m, 'image', None)
    return np.asarray(g.vertices, float), np.asarray(g.faces), None if uv is None else np.asarray(uv), None if t is None else np.asarray(t.convert('RGB'))
def similarity(A, B, scale=True):
    """best s,R,t with B = s R A + t"""
    a, b = A.mean(0), B.mean(0); U, S, Vt = np.linalg.svd((B - b).T @ (A - a) / len(A)); D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))]); R = U @ D @ Vt
    k = np.trace(np.diag(S) @ D) / ((A - a) ** 2).sum(1).mean() if scale else 1.; return k, R, b - k * R @ a
def ruler(im, step=100, x0=0., y0=0., per=1., down=1, every=1):
    """labelled grid drawn on a picture: value = x0 + pixel*per. down=-1 when values fall down the picture"""
    o = im.copy(); H, W = o.shape[:2]
    for k in range(int(W / step) + 1): x = int(k * step); cv2.line(o, (x, 0), (x, H), (110, 110, 110), 1); cv2.putText(o, f'{x0 + x * per:g}', (x + 2, 12), 0, .4, (0, 255, 255), 1, cv2.LINE_AA)
    for k in range(int(H / step) + 1): y = int(k * step); cv2.line(o, (0, y), (W, y), (110, 110, 110), 1); cv2.putText(o, f'{y0 + down * y * per:g}', (2, y + 12), 0, .4, (0, 255, 255), 1, cv2.LINE_AA)
    return o
def sheet(ims, cols, file, labels=None, size=None, q=88):
    """contact sheet; every picture fitted into the same cell"""
    h, w = size or (max(i.shape[0] for i in ims), max(i.shape[1] for i in ims)); L = []
    for k, im in enumerate(ims):
        s = min(w / im.shape[1], h / im.shape[0]); im = cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC); c = np.zeros((h, w, 3), np.uint8); c[:im.shape[0], :im.shape[1]] = im
        if labels: cv2.putText(c, str(labels[k]), (6, 24), 0, .65, (0, 0, 0), 4, cv2.LINE_AA); cv2.putText(c, str(labels[k]), (6, 24), 0, .65, (80, 255, 255), 1, cv2.LINE_AA)
        L.append(c)
    while len(L) % cols: L.append(np.zeros((h, w, 3), np.uint8))
    cv2.imwrite(file, np.vstack([np.hstack(L[k:k + cols]) for k in range(0, len(L), cols)]), [1, q]); print('wrote', file)
