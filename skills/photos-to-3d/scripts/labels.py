"""labels.py labels.json --font Arial [--light] [--shots 7] : fits many printed labels at once (keycaps, control panel, dial numbers) -> labels_fit.json and a picture to check by eye. Find the font with typefit.py on one or two clear words first.
labels.json  {"Q":{"text":"Q","at":[X,Y,Z],"w":13,"h":14,"family":"letters"}, ...}   at = middle of the patch to search, w x h = its size in object units, big enough for the label plus some blank round it. "u","v" = right and up on that face (default 1,0,0 and 0,1,0). "size":[3.3,4.2] = letter size (em) range, best given: it is em, about 1.4 times the height of a capital.
family = labels that share one size and width. The size is chosen for the whole family together, because each label's own best fit is noisy and makes the set look uneven. The place is then the middle of the fits in several photos.
Result: x, y = left end of the text on its baseline, from the middle of the patch. em, width (1 = the font's own), photos used, spread, score (under .6 = look at it: wrong font, worn, or not there)."""
import argparse, glob
from camlib import *
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
A = argparse.ArgumentParser(); A.add_argument('labels'); A.add_argument('--font', required=True); A.add_argument('--light', action='store_true'); A.add_argument('--shots', type=int, default=7); a = A.parse_args(); cs = Cams(); L = load(a.labels); cv2.setNumThreads(1); IM = {}
def find(q):
    if os.path.exists(q): return q
    f = [f for d in ('/System/Library/Fonts', '/Library/Fonts', os.path.expanduser('~/Library/Fonts'), '/usr/share/fonts') for f in glob.glob(d + '/**/*.[to]t[fc]', recursive=True) if os.path.splitext(os.path.basename(f))[0].lower() == q.lower()]; return f[0] if f else sys.exit(f'no font file named {q}')
FILE = find(a.font)
def setup(k):       # the sharpest photos of this patch, flattened
    q = L[k]; o, u, v = np.array(q['at'], float), np.array(q.get('u', [1, 0, 0]), float), np.array(q.get('v', [0, 1, 0]), float); n = np.cross(u, v); C = o + np.array([[x, y] for x in (-.5, 0, .5) for y in (-.5, 0, .5)]) @ np.array([u * q['w'], v * q['h']]); R = []
    for m in cs.names:
        d = cs.center(m) - o
        if d @ n / np.linalg.norm(d) < .35 or not cs.seen(C, m).all(): continue
        e = q['w'] * .1; R.append((np.linalg.svd(np.array([cs.proj(o + e * w, m) - cs.proj(o, m) for w in (u, v)]) / e, compute_uv=False)[-1], m))
    return [(s, m) for s, m in sorted(R, reverse=True)[:a.shots]]
P = {k: setup(k) for k in L}; none = [k for k in L if not P[k]]; none and print('no photo shows:', none); best1 = [P[k][0][0] for k in L if P[k]]; PPU = min(30., float(np.median(best1)) * 1.1) if best1 else sys.exit('nothing to fit')
need = sorted({m for p in P.values() for _, m in p})
with ThreadPoolExecutor(6) as e: IM = dict(zip(need, e.map(photo, need)))
def patch(k, m):
    q = L[k]; W, H = int(q['w'] * PPU), int(q['h'] * PPU); gx, gy = np.meshgrid((np.arange(W) + .5) / PPU - q['w'] / 2, q['h'] / 2 - (np.arange(H) + .5) / PPU); u = cs.proj(np.array(q['at'], float) + gx[..., None] * np.array(q.get('u', [1, 0, 0]), float) + gy[..., None] * np.array(q.get('v', [0, 1, 0]), float), m).astype(np.float32); return cv2.remap(IM[m], u[..., 0], u[..., 1], cv2.INTER_CUBIC)
def ink(c): g = np.log(cv2.GaussianBlur(c.astype(np.float32) + 4, (0, 0), PPU * .05)).mean(2); g = cv2.blur(g, (int(PPU * 2.5),) * 2) - g; return (-g if a.light else g).astype(np.float32)
def tpl(t, em, wd):
    f = ImageFont.truetype(FILE, max(8, round(em * PPU * 4))); b = f.getbbox(t, anchor='ls'); im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), t, font=f, fill=255, anchor='ls'); im = im.resize((max(3, round(im.width * wd / 4)), max(3, round(im.height / 4))), Image.BOX); p = int(PPU * .4); return cv2.GaussianBlur(cv2.copyMakeBorder(np.asarray(im, np.float32) / 255, p, p, p, p, cv2.BORDER_CONSTANT), (0, 0), PPU * .066), ((4 - b[0]) / 4 * wd + p, (4 - b[1]) / 4 + p)
def fit(g, k, em, wd, near=None):
    T, (ox, oy) = tpl(L[k]['text'], em, wd); q = L[k]
    if T.shape[0] >= g.shape[0] or T.shape[1] >= g.shape[1]: return -1., 0., 0.
    m = cv2.matchTemplate(g, T, cv2.TM_CCOEFF_NORMED)
    if near:
        X, Y = (np.arange(m.shape[1]) + ox) / PPU - q['w'] / 2, q['h'] / 2 - (np.arange(m.shape[0]) + oy) / PPU; r = .25 * em; m[:, np.abs(X - near[0]) > r] = -1; m[np.abs(Y - near[1]) > r] = -1
    _, s, _, (x, y) = cv2.minMaxLoc(m); return float(s), (x + ox) / PPU - q['w'] / 2, q['h'] / 2 - (y + oy) / PPU
def first(k):
    q = L[k]; g = [ink(patch(k, m)) for _, m in P[k][:3]]; lo, hi = q.get('size', [q['h'] * .2, q['h'] * .75]); T = [(em, wd) for em in np.geomspace(lo, hi, 9 if 'size' in q else 16) for wd in (.8, .87, .94, 1., 1.06)]; return k, {t: [fit(x, k, *t) for x in g] for t in T}
def place(j):
    k, em, wd, near = j; F = [(m, *fit(ink(patch(k, m)), k, em, wd, near)) for _, m in P[k]]; F = [f for f in F if f[1] > .5] or sorted(F, key=lambda f: -f[1])[:1]; q = np.array([f[2:] for f in F]); c = np.median(q, 0); return k, dict(text=L[k]['text'], at=L[k]['at'], x=round(float(c[0]), 3), y=round(float(c[1]), 3), em=round(float(em), 3), width=round(float(wd), 3), photos=len(F), spread=round(float(np.abs(q - c).max(1).mean()), 3), score=round(float(np.median([f[1] for f in F])), 2))
ks = [k for k in L if P[k]]; fam = {}; [fam.setdefault(L[k].get('family', L[k]['text']), []).append(k) for k in ks]
with ThreadPoolExecutor(8) as e:
    R = dict(e.map(first, ks)); J = []
    for f, K in fam.items():
        key = set.intersection(*(set(R[k]) for k in K)) or sys.exit(f'family {f}: give all its labels the same "size" range and patch height'); s = lambda t: sum(np.median([x[0] for x in R[k][t]]) for k in K); t = max(key, key=s); fine = [(t[0] * i, min(1.25, t[1] * j)) for i in (.94, .97, 1, 1.03, 1.06) for j in (.95, .975, 1, 1.025, 1.05)]
        G = {k: [ink(patch(k, m)) for _, m in P[k][:3]] for k in K}; near = {k: max(R[k][t])[1:] for k in K}; S = list(e.map(lambda q: sum(np.median([fit(g, k, *q, near[k])[0] for g in G[k]]) for k in K), fine)); t = fine[int(np.argmax(S))]; print(f'{f}: em {t[0]:.2f}, width {t[1]:.2f}, {len(K)} labels'); J += [(k, *t, near[k]) for k in K]
    out = dict(e.map(place, J))
save('labels_fit.json', dict(font=FILE, labels=out)); weak = [k for k, r in out.items() if r['score'] < .6 or r['photos'] < 2]; print(f"{len(out)} labels, middle spread {np.median([r['spread'] for r in out.values()]):.2f}, middle score {np.median([r['score'] for r in out.values()]):.2f}", f'<- look at: {weak}' if weak else '')
I = []
for k, r in out.items():
    c = patch(k, P[k][0][1]); s = 4; f = ImageFont.truetype(FILE, max(8, round(r['em'] * PPU * s))); im = Image.new('L', (int(c.shape[1] * s / r['width']), c.shape[0] * s)); ImageDraw.Draw(im).text(((r['x'] + L[k]['w'] / 2) * PPU * s / r['width'], (L[k]['h'] / 2 - r['y']) * PPU * s), r['text'], font=f, fill=255, anchor='ls'); m = np.asarray(im.resize((c.shape[1] * 2, c.shape[0] * 2), Image.BOX)); c = cv2.resize(c, None, fx=2, fy=2); cv2.drawContours(c, cv2.findContours((m > 127).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (0, 220, 0), 1); I.append(c)
sheet(I, 10, path('sheets/labels.jpg'), list(out), size=(220, 220))
