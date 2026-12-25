"""views.py <mesh.glb> [out.jpg] : six straight-on views and two oblique ones of a mesh in its own axes, with size labels. First thing to run on any scan:
a scan can report every photo placed and still be the floor, or two half objects."""
import sys
from camlib import *
V, F, UV, T = mesh(sys.argv[1]); lo, hi = V.min(0), V.max(0); print('size', (hi - lo).round(4), 'faces', len(F)); c = (lo + hi) / 2; h = np.linalg.norm(hi - lo) / 2 * 1.02; W = 640; ims, lab = [], []
C = None if UV is None or T is None else T[np.clip(((1 - UV[:, 1]) * T.shape[0]).astype(int), 0, T.shape[0] - 1), np.clip((UV[:, 0] * T.shape[1]).astype(int), 0, T.shape[1] - 1)][:, ::-1]
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-15
for name, t, up in (('+x', (1, 0, 0), (0, 1, 0)), ('-x', (-1, 0, 0), (0, 1, 0)), ('+y', (0, 1, 0), (0, 0, -1)), ('-y', (0, -1, 0), (0, 0, 1)), ('+z', (0, 0, 1), (0, 1, 0)), ('-z', (0, 0, -1), (0, 1, 0)), ('oblique', (1, .8, 1), (0, 1, 0)), ('oblique back', (-1, .8, -1), (0, 1, 0))):
    t = np.array(t, float) / np.linalg.norm(t); r = np.cross(up, t); r /= np.linalg.norm(r); u = np.cross(t, r); X = V - c; D, I, B = rast(np.c_[W / 2 + X @ r * W / 2 / h, W / 2 - X @ u * W / 2 / h], 4 * h - X @ t, F, W, W); ok = I >= 0; im = np.full((W, W, 3), 60, np.uint8)
    sh = np.abs(N[I[ok]] @ t)[:, None]; im[ok] = (np.full(3, 225.) if C is None else (C[F[I[ok]]] * B[ok][..., None]).sum(1)) * (.35 + .65 * sh); ims.append(im); lab.append(f'from {name}')
sheet(ims, 4, sys.argv[2] if len(sys.argv) > 2 else path('sheets/views.jpg'), lab)
