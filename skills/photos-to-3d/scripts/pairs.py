"""pairs.py model.blend [--scale 100] [--ids a,b] [--px 800] [--samples 24]   or   pairs.py obj.glb --web web/ : one zoomed photo | model picture per part and photo -> review/<id>.jpg, for the reviewer.
Reads parts.json, the list of every part, label, mark and fixing, written in step 1 and kept up to date:
[{"id":"led-caps","what":"small round hole, CAPS printed above it","photos":["5642","5690"],"at":[X,Y,Z],"half":200,"state":"built","big":false}, ...]
  at = its middle in cams.json units, half = half the crop in photo pixels (or {"5642":300,"5690":150}). Two photos from different sides when there are two. state: todo | built | guess | left-out (the last two need a "note"). big: true for main shapes, checked before details.
Also hides one or two altered pairs among the real ones. A reviewer that passes those was not looking, and gate.py throws that review away.
--web uses full-frame pictures from web/shot.mjs ('cam=<photo>', DSF=2) and writes to review_web/."""
import argparse, hashlib, random, shutil, subprocess
from camlib import *
A = argparse.ArgumentParser(); A.add_argument('model'); A.add_argument('--scale', type=float, default=1); A.add_argument('--ids', default=''); A.add_argument('--px', type=int, default=800); A.add_argument('--samples', type=int, default=24); A.add_argument('--web'); A.add_argument('--big', action='store_true'); a = A.parse_args()
cs = Cams(); PT = load('parts.json'); out = 'review_web' if a.web else 'review'; ids = [i for i in a.ids.split(',') if i]; stamp = hashlib.md5(open(path(a.model), 'rb').read()).hexdigest(); J = []; os.makedirs(path(out), exist_ok=True)
dup = {p['id'] for p in PT if [q['id'] for q in PT].count(p['id']) > 1}; dup and sys.exit(f'same id twice in parts.json: {dup}')
for p in PT:
    if p.get('state') != 'built' or (ids and p['id'] not in ids) or (a.big and not p.get('big')): continue
    for n in p.get('photos', []):
        if n not in cs: print(f"{p['id']}: no trusted camera for {n}"); continue
        c = cs.p[n]; Y = c['R'] @ np.array(p['at'], float) + c['t']; u = Y[:2] / Y[2] * c['f'] + [c['cx'], c['cy']]; h = p.get('half', 300); h = h[n] if isinstance(h, dict) else h     # pixels with lens bending taken out, as the renders have none
        if Y[2] < 0 or not (0 < u[0] < c['w'] and 0 < u[1] < c['h']): print(f"{p['id']}: its spot is outside photo {n}"); continue
        J.append((p, n, [float(v) for v in (u[0] - h, u[1] - h, u[0] + h, u[1] + h)]))
if not J: sys.exit('nothing to compare: no part is "built" with a photo and a position')
R = random.Random(); ctl = R.sample(J, min(len(J), 1 if len(J) < 12 else 2)); L = [(f'{p["id"]}.{n}', p, n, b, None) for p, n, b in J]
wider = lambda b, k: [(b[0] + b[2]) / 2 - (b[2] - b[0]) / 2 * k, (b[1] + b[3]) / 2 - (b[3] - b[1]) / 2 * k, (b[0] + b[2]) / 2 + (b[2] - b[0]) / 2 * k, (b[1] + b[3]) / 2 + (b[3] - b[1]) / 2 * k]
if not ids:     # each altered pair is a second, wider look at a real part. An honest second look goes in beside them, so the name gives nothing away
    L += [(f'{p["id"]}.{n}.wide', p, n, wider(b, 1.35), R.choice(['move', 'grow'])) for p, n, b in ctl]; rest = [j for j in J if j not in ctl]; L += [(f'{p["id"]}.{n}.wide', p, n, wider(b, 1.35), None) for p, n, b in R.sample(rest, min(len(rest), len(ctl)))]
if not a.web:
    tmp = path(out, 'shots'); shutil.rmtree(tmp, ignore_errors=True); log = subprocess.run(['blender', '-b', '--python-exit-code', '1', '--python', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shot.py'), '--', path(a.model), path('cams.json'), tmp, str(a.px), str(a.samples)] + [f"{n}@{','.join(f'{v:.1f}' for v in b)}={k}" for k, _, n, b, _ in L], env={**os.environ, 'SCALE': str(a.scale)}, capture_output=True, text=True)
    if log.returncode: sys.exit('render failed:\n' + log.stdout[-1500:] + log.stderr[-1500:])
old = json.load(open(path(out, 'pairs.json')))['pairs'] if ids and os.path.exists(path(out, 'pairs.json')) else {}; made = {}
if not ids: [os.remove(path(out, f)) for f in os.listdir(path(out)) if f.endswith('.jpg')]
def crop(im, b, k=1., o=(0, 0)):
    M = np.float32([[a.px / (b[2] - b[0]), 0, 0], [0, a.px / (b[3] - b[1]), 0]]); q = M.copy(); q[:, :2] /= k; q[0, 2] = -(b[0] - o[0]) * M[0, 0]; q[1, 2] = -(b[1] - o[1]) * M[1, 1]; return cv2.warpAffine(im, q, (a.px, a.px), flags=cv2.INTER_AREA if q[0, 0] < 1 else cv2.INTER_CUBIC, borderValue=(90, 90, 90))
for key, p, n, b, w in L:
    c = cs.p[n]; ph = photo(n); ph = cv2.undistort(ph, np.array([[c['f'], 0, c['cx']], [0, c['f'], c['cy']], [0, 0, 1.]]), np.array([c['k1'], c['k2'], 0, 0])) if c['k1'] or c['k2'] else ph; left = crop(ph, b)
    if a.web:
        f = f'{a.web}/{n}.png'
        if not os.path.exists(f): print(f'{key}: no {f}, take it with shot.mjs cam={n}'); continue
        r = cv2.imread(f, 1); right = crop(r, b, r.shape[1] / c['w'])
    else: r = cv2.imread(f"{tmp}/{key}.png", -1); al = r[..., 3:] / 255.; right = cv2.resize((r[..., :3] * al + 90 * (1 - al)).astype(np.uint8), (a.px, a.px))
    if w: s, d = (1., .07 * a.px) if w == 'move' else (1.14, 0.); right = cv2.warpAffine(right, np.float32([[s, 0, (1 - s) * a.px / 2 + d], [0, s, (1 - s) * a.px / 2 + d]]), (a.px, a.px), borderMode=cv2.BORDER_REFLECT)
    im = np.hstack([left, np.full((a.px, 8, 3), 255, np.uint8), right]); cv2.imwrite(path(out, key + '.jpg'), im, [1, 88]); made[key] = dict(part=p['id'], photo=n, model=stamp, what=p.get('what', ''))
made = {**old, **made}; json.dump(dict(model=stamp, file=a.model, pairs=made), open(path(out, 'pairs.json'), 'w'), indent=1)
if not ids: save(f'.control_{out}.json', [k for k, _, _, _, w in L if w])
open(path(out, 'parts.txt'), 'w').write('\n'.join(f'{k}: {v["what"]}' for k, v in sorted(made.items())) + '\n')
print(f'{len(made)} pictures in {out}/ (left photo, right model). Now give a FRESH agent references/reviewer.md and this folder. Do not judge them yourself, and do not tell it what you fixed')
