"""typefit.py <crop.png> <out.png> "TEXT" [--light] [--fonts Helvetica,Arial] [--top 6] : which installed font, size, width and angle a printed word is set in.
crop = one word (one line) from flat.py --best 1, about 15+ px per mm. --light when the letters are lighter than the ground.
Prints a ranking and draws crop | best fits, so the shapes can be judged by eye: the best score is not always the right font (check 1, 4, G, R, terminals).
Use one font and one size for a whole family of labels; keeping each label's own noisy best fit makes the set look uneven."""
import argparse, glob, os
from camlib import *
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import minimize
from concurrent.futures import ProcessPoolExecutor
A = argparse.ArgumentParser(); A.add_argument('crop'); A.add_argument('out'); A.add_argument('text'); A.add_argument('--light', action='store_true'); A.add_argument('--fonts', default=''); A.add_argument('--top', type=int, default=6); a = A.parse_args()
g = cv2.imread(a.crop, 0).astype(np.float32); g = g if a.light else 255 - g; g -= cv2.GaussianBlur(cv2.erode(g, np.ones((3, 3))), (0, 0), max(g.shape) / 3); g = np.clip((g - np.percentile(g, 20)) / (np.percentile(g, 99) - np.percentile(g, 20) + 1e-6), 0, 1)
k = min(1, 700 / g.shape[1])
_b = cv2.GaussianBlur(cv2.imread(a.crop, 0).astype(np.float32), (0, 0), 3)
if np.percentile(_b, 99) - np.percentile(_b, 1) < 25: raise SystemExit('no clear print in this crop: check where flat.py was aimed')
g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); H, W = g.shape; ys, xs = np.nonzero(g > .5); BX = np.percentile(xs, [.5, 99.5]); BY = np.percentile(ys, [.5, 99.5])
def fonts():
    L = []
    for d in ('/System/Library/Fonts', '/System/Library/Fonts/Supplemental', '/Library/Fonts', os.path.expanduser('~/Library/Fonts'), '/usr/share/fonts'):
        for f in glob.glob(d + '/**/*.[to]t[fc]', recursive=True):
            for i in range(14 if f.endswith('c') else 1):
                try: q = ImageFont.truetype(f, 20, index=i); nm = ' '.join(q.getname()); L.append((nm, f, i))
                except Exception: break
    u = {n: (n, f, i) for n, f, i in L if not any(b in n for b in ('Emoji', 'Symbol', 'Wingdings', 'Webdings', 'LastResort', 'Braille'))}
    return [v for n, v in sorted(u.items()) if not a.fonts or any(q.lower() in n.lower() for q in a.fonts.split(','))]
def glyph(f, i):
    q = ImageFont.truetype(f, 160, index=i); b = q.getbbox(a.text); im = Image.new('L', (b[2] - b[0] + 40, b[3] - b[1] + 40)); ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), a.text, 255, font=q); return np.asarray(im, np.float32) / 255
def place(G, p): h, w = G.shape; c, s = np.cos(p[4]), np.sin(p[4]); M = np.array([[p[2] * c, -p[3] * s, 0], [p[2] * s, p[3] * c, 0]]); M[:, 2] = [p[0], p[1]] - M[:, :2] @ [w / 2, h / 2]; return cv2.warpAffine(G, M, (W, H), flags=cv2.INTER_AREA)
def fit(v):
    cv2.setNumThreads(1)
    try: G = glyph(v[1], v[2])
    except Exception: return None
    if (G > .5).sum() < 50: return None
    ww, hh = G.shape[1] - 40, G.shape[0] - 40; p = np.array([BX.mean(), BY.mean(), np.ptp(BX) / ww, np.ptp(BY) / hh, 0.])
    for b in (5, 1.5):
        T = cv2.GaussianBlur(g, (0, 0), b); c = lambda q: float(((cv2.GaussianBlur(place(G, q), (0, 0), b) - T) ** 2).sum() / (T ** 2).sum()) + (10 * abs(q[4]) if abs(q[4]) > .2 else 0) + (5 if not .6 < q[2] * ww / np.ptp(BX) < 1.6 or not .6 < q[3] * hh / np.ptp(BY) < 1.6 else 0); p = minimize(c, p, method='Powell', options=dict(maxiter=8, xtol=1e-3, ftol=1e-4, direc=np.diag([3, 3, p[2] * .04, p[3] * .04, .01]))).x
    return c(p), v, p, p[2] / p[3]
if __name__ == '__main__':
    with ProcessPoolExecutor(8) as e: R = sorted((r for r in e.map(fit, fonts(), chunksize=8) if r), key=lambda r: r[0])
    print('score (lower is better) | natural width/height should be near 1.00, else the font is wrong, the crop is stretched, or the word is letter-spaced (then fit single letters)')
    for r in R[:a.top]: cap = r[2][3] * 160 / k; print(f'{r[0]:.3f}  {r[1][0]:34s} width/height {r[3]:.3f}  angle {np.degrees(r[2][4]):.2f}  em {cap:.1f}px of the crop  centre {r[2][0] / k:.1f},{r[2][1] / k:.1f}  {os.path.basename(r[1][1])}#{r[1][2]}')
    ims, lab = [cv2.cvtColor((g * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)], ['photo']
    for r in R[:a.top]: f = place(glyph(r[1][1], r[1][2]), r[2]); ims.append((np.dstack([g, f * .5 + g * .5, f]) * 255).astype(np.uint8)); lab.append(f'{r[0]:.3f} {r[1][0]}')
    sheet([cv2.copyMakeBorder(i, 30, 4, 4, 4, cv2.BORDER_CONSTANT) for i in ims], 1 if W > 3 * H else 3, a.out, lab)
