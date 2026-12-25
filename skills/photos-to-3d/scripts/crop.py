"""crop.py <out.jpg> <half px> X,Y,Z name name ... : the same 3D point cut out of several photos with pixel rulers, for reading off exact spots (feed them to points.py).
crop.py <out.jpg> --photo NAME [x0,y0,x1,y1] : one photo, whole or part, with rulers. Needs no cameras: use it for the very first clicks.
Without names, uses the 8 solved photos that see it largest. Does not know what hides the point: photos taken from the far side show whatever is in front. If the marked spot lands on different things, those cameras are wrong there."""
import sys
from camlib import *
if '--photo' in sys.argv:
    i = sys.argv.index('--photo'); im = photo(sys.argv[i + 1]); H, W = im.shape[:2]; b = [int(float(v)) for v in sys.argv[i + 2].split(',')] if len(sys.argv) > i + 2 else [0, 0, W, H]; x0, y0, x1, y1 = max(b[0], 0), max(b[1], 0), min(b[2], W), min(b[3], H); k = 1500 / max(x1 - x0, y1 - y0); im = cv2.resize(im[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); st = min((s for s in (5, 10, 20, 50, 100, 200, 500) if s * k >= 70), default=500)
    for hor, a, z in ((1, x0, x1), (0, y0, y1)):
        for v in range((a // st + 1) * st, z, st):
            p = int((v - a) * k); cv2.line(im, (p, 0) if hor else (0, p), (p, im.shape[0]) if hor else (im.shape[1], p), (0, 0, 255), 1); [cv2.putText(im, str(v), (p + 2, 13) if hor else (2, p - 3), 0, .42, c, t, cv2.LINE_AA) for c, t in (((0, 0, 0), 3), ((0, 255, 255), 1))]
    cv2.imwrite(sys.argv[1], im); print(f'wrote {sys.argv[1]}, rulers in photo pixels'); sys.exit(0)
out, h = sys.argv[1], int(sys.argv[2]); X = np.array([float(v) for v in sys.argv[3].strip().split(',')]); cs = Cams(); ns = sys.argv[4:]; no = [n for n in ns if n not in cs]; no and print('no trusted camera for', no, '(left out)'); ns = [n for n in ns if n in cs]
if not ns: ns = [n for n in sorted(cs.names, key=lambda n: -cs.p[n]['f'] / np.linalg.norm(cs.center(n) - X)) if cs.seen(X, n, 60)][:8]
R = []
for n in ns:
    p = cs.proj(X, n).round().astype(int); im = cv2.warpAffine(photo(n), np.float32([[1, 0, h - p[0]], [0, 1, h - p[1]]]), (2 * h, 2 * h)); f = 480 / (2 * h); im = cv2.resize(im, (480, 480), interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC); st = max(10, round(h / 5, -1 if h < 500 else -2))
    for ax in (0, 1):
        for v in np.arange(np.ceil((p[ax] - h) / st) * st, p[ax] + h, st):
            k = int((v - p[ax] + h) * f); a, b = ((k, 0), (k, 9)) if ax == 0 else ((0, k), (9, k)); cv2.line(im, a, b, (0, 0, 255), 2); cv2.putText(im, str(int(v)), (k + 2, 20) if ax == 0 else (11, k + 4), 0, .38, (0, 0, 255), 1, cv2.LINE_AA)
    cv2.drawMarker(im, (240, 240), (255, 0, 255), cv2.MARKER_CROSS, 16, 1); [cv2.putText(im, n, (470 - 12 * len(n), 468), 0, .6, c, t, cv2.LINE_AA) for c, t in (((0, 0, 0), 4), ((80, 255, 255), 1))]; R.append(im)
sheet(R, 4, out) if R else sys.exit('nothing to show')
