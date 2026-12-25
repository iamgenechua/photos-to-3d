"""cut.py <long side px> <outDir> [--ring PX] [--skin] [--only a,b]  : photos + masks -> grey-background pictures for the scanner, full frame and EXIF kept.
--ring keeps this many px (at 1024 long side) of surroundings, for plain or soft objects that need something to track (a belt on a shirt).
--skin removes skin-coloured areas (object held in a hand). Never crop: cropping breaks the lens geometry."""
import argparse, os
from camlib import *
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
A = argparse.ArgumentParser(); A.add_argument('size', type=int); A.add_argument('out'); A.add_argument('--ring', type=int, default=0); A.add_argument('--skin', action='store_true'); A.add_argument('--only', default=''); a = A.parse_args()
def one(n):
    im = Image.open(path('photos', n + '.jpg')); kw = {k: im.info[k] for k in ('exif', 'icc_profile') if im.info.get(k)}; s = min(1, a.size / max(im.size)); im = im.convert('RGB').resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    m = maskof(n, im.size)
    if m is None: return n, 'no mask'
    x = np.asarray(im).copy(); m = m.astype(np.uint8)
    if a.skin:
        r, g, b = [x[..., k].astype(float) for k in range(3)]; sk = (m > 0) & (r > 80) & (r > g * 1.24) & (g > b * 1.02) & (r - b > 42); k = max(3, a.size // 400 | 1); E_ = np.ones((k, k), np.uint8)
        m[cv2.dilate(cv2.dilate(cv2.erode(sk.astype(np.uint8), E_), E_), np.ones((5 * k, 5 * k), np.uint8)) > 0] = 0
    if a.ring: k = int(a.ring * max(im.size) / 1024) | 1; m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    x[m == 0] = 128
    Image.fromarray(x).save(path(a.out, n + '.jpg'), quality=95, subsampling=0, **kw); cv2.imwrite(path(a.out, n + '.mask.png'), m * 255); return n, None
if __name__ == '__main__':
    os.makedirs(path(a.out), exist_ok=True); ns = [n for n in sorted(load('photos.json')) if not a.only or n in a.only.split(',')]
    with ProcessPoolExecutor(6) as e: R = list(e.map(one, ns))
    print(len(R), 'cut; skipped (no mask):', [n for n, w in R if w]); g = [n for n, w in R if not w]
    for k in range(0, len(g), 40): sheet([cv2.imread(path(a.out, n + '.jpg'), cv2.IMREAD_COLOR | cv2.IMREAD_REDUCED_COLOR_8 | cv2.IMREAD_IGNORE_ORIENTATION) for n in g[k:k + 40]], 8, path(f'sheets/{a.out}_{k // 40}.jpg'), g[k:k + 40], (240, 240))
