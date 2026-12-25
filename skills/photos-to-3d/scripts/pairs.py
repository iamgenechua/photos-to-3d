"""pairs.py model.blend [--scale 100] [--big] [--px 800] [--batch 16]   or   pairs.py obj.glb --web web/ : one zoomed photo | model picture per part and photo -> review/<id>.jpg, for the reviewers.
Reads parts.json, the list of every part, label, mark and fixing, written in step 1 and kept up to date:
[{"id":"led-caps","what":"small round hole, CAPS printed above it","photos":["5642","5690"],"at":[X,Y,Z],"half":200,"state":"built","big":false}, ...]
  at = its middle in cams.json units, half = half the crop in photo pixels (or {"5642":300,"5690":150}). Two photos from different sides for the parts that matter, one for the rest. state: todo | built | guess | left-out (the last two need a "note").
  big: true for the 6 to 12 main shapes. Parts that repeat (keys, vents, screws) go in as one entry per row or group, not one each: 30 to 50 entries is plenty, and every picture costs review time.
--big       shape stage: only the main shapes, and the reviewer is told not to fail missing lettering or finish.
--batch N   pictures per reviewer. Prints how many reviewers to start; run them at the same time.
--ids a,b   quick look for yourself: only those parts, into look/. Never counts as a review.
--web       uses full-frame pictures from web/shot.mjs ('cam=<photo>', DSF=2) and writes to review_web/.
Run it again after changes: pictures that look the same as last time and had no big fault keep their verdict, only the rest goes back to review.
Each batch hides one altered picture. A reviewer that passes it was not looking, and gate.py throws that batch away."""
import argparse, glob, hashlib, random, shutil, subprocess
from camlib import *
from reviews import read, get
A = argparse.ArgumentParser(); A.add_argument('model'); A.add_argument('--scale', type=float, default=1); A.add_argument('--ids', default=''); A.add_argument('--px', type=int, default=800); A.add_argument('--samples', type=int, default=24); A.add_argument('--batch', type=int, default=16); A.add_argument('--web'); A.add_argument('--big', action='store_true'); a = A.parse_args()
cs = Cams(); PT = load('parts.json'); ids = [i for i in a.ids.split(',') if i]; out = 'look' if ids else 'review_web' if a.web else 'review'; stamp = hashlib.md5(open(path(a.model), 'rb').read()).hexdigest(); J = []; os.makedirs(path(out), exist_ok=True)
dup = {p['id'] for p in PT if [q['id'] for q in PT].count(p['id']) > 1}; dup and sys.exit(f'same id twice in parts.json: {dup}')
for p in PT:
    if p.get('state') != 'built' or (ids and p['id'] not in ids) or (a.big and not p.get('big')): continue
    for n in p.get('photos', []):
        if n not in cs: print(f"{p['id']}: no trusted camera for {n}"); continue
        c = cs.p[n]; Y = c['R'] @ np.array(p['at'], float) + c['t']; u = Y[:2] / Y[2] * c['f'] + [c['cx'], c['cy']]; h = p.get('half', 300); h = h[n] if isinstance(h, dict) else h     # pixels with lens bending taken out, as the renders have none
        if Y[2] < 0 or not (0 < u[0] < c['w'] and 0 < u[1] < c['h']): print(f"{p['id']}: its spot is outside photo {n}"); continue
        J.append((f'{p["id"]}.{n}', p, n, [float(v) for v in (u[0] - h, u[1] - h, u[0] + h, u[1] + h)]))
if not J: sys.exit('nothing to compare: no part is "built" with a photo and a position')
def box(b, k=1., d=0.): x, y, h = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) / 2; return [x - h * k + d * h, y - h * k + d * h, x + h * k + d * h, y + h * k + d * h]
def render(L):      # [(name, photo, box)] -> {name: picture}
    if a.web:
        R = {}
        for k, n, b in L:
            f = f'{a.web}/{n}.png'
            if not os.path.exists(f): print(f'{k}: no {f}, take it with shot.mjs cam={n}'); continue
            r = cv2.imread(f, 1); R[k] = crop(r, b, r.shape[1] / cs.p[n]['w'])
        return R
    if not L: return {}
    tmp = path(out, 'shots'); shutil.rmtree(tmp, ignore_errors=True); log = subprocess.run(['blender', '-b', '--python-exit-code', '1', '--python', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shot.py'), '--', path(a.model), path('cams.json'), tmp, str(a.px), str(a.samples)] + [f"{n}@{','.join(f'{v:.1f}' for v in b)}={k}" for k, n, b in L], env={**os.environ, 'SCALE': str(a.scale)}, capture_output=True, text=True); R = {}
    if log.returncode: sys.exit('render failed:\n' + log.stdout[-1500:] + log.stderr[-1500:])
    for k, _, _ in L: r = cv2.imread(f'{tmp}/{k}.png', -1); al = r[..., 3:] / 255.; R[k] = cv2.resize((r[..., :3] * al + 90 * (1 - al)).astype(np.uint8), (a.px, a.px))
    shutil.rmtree(tmp, ignore_errors=True); return R
def crop(im, b, k=1.): M = np.float32([[a.px / (b[2] - b[0]) / k, 0, -b[0] * a.px / (b[2] - b[0])], [0, a.px / (b[3] - b[1]) / k, -b[1] * a.px / (b[3] - b[1])]]); return cv2.warpAffine(im, M, (a.px, a.px), flags=cv2.INTER_AREA if M[0, 0] < 1 else cv2.INTER_CUBIC, borderValue=(90, 90, 90))
def write(k, n, b, right): c = cs.p[n]; ph = photo(n); ph = cv2.undistort(ph, np.array([[c['f'], 0, c['cx']], [0, c['f'], c['cy']], [0, 0, 1.]]), np.array([c['k1'], c['k2'], 0, 0])) if c['k1'] or c['k2'] else ph; cv2.imwrite(path(out, k + '.jpg'), np.hstack([crop(ph, b), np.full((a.px, 8, 3), 255, np.uint8), right]), [1, 88])
if ids: R = render([(k, n, b) for k, _, n, b in J]); [write(k, n, b, R[k]) for k, _, n, b in J if k in R]; print(f'{len(R)} pictures in look/ (left photo, right model), for you only'); sys.exit(0)
old = get(f'{out}/pairs.json'); V, E, _ = read(out) if old and all('batch' in p for p in old['pairs'].values()) else ({}, ([], []), {}); keep = {}; R = render([(k, n, b) for k, _, n, b in J]); J = [j for j in J if j[0] in R]
soft = lambda im: cv2.GaussianBlur(im.astype(np.float32), (0, 0), 3)
for k, p, n, b in J:        # same view, same look, nothing big found last time: the verdict stands
    q = (old or {'pairs': {}})['pairs'].get(k); f = path(out, k + '.jpg')
    if k in V and not V[k][0] and q and q.get('stage') == ('shape' if a.big else 'full') and np.allclose(q['box'], b, atol=.6) and os.path.exists(f) and (o := cv2.imread(f)) is not None and o.shape[0] == a.px and np.abs(soft(o[:, -a.px:]) - soft(R[k])).max() < 12: keep[k] = V[k]
[os.remove(f) for f in glob.glob(path(out, '*.jpg')) + glob.glob(path(out, 'review_*.json')) + glob.glob(path(out, 'parts_*.txt'))]
E[0] and [keep.pop(k) for k in random.sample(sorted(keep), min(4, len(keep)))]      # a fault said of the whole model has to be looked at again, on a few pictures
todo = [j for j in J if j[0] not in keep]; B = [todo[i:i + a.batch] for i in range(0, len(todo), a.batch)]; G = random.Random(); made, ctl, extra = {}, [], []
if len(B) > 1 and len(B[-1]) < a.batch / 3: B[-2] += B.pop()
for i, L in enumerate(B, 1):    # the altered picture is a second, slightly wider look at a real part. An honest second look goes in beside it, so the name gives nothing away
    pick = G.sample(L, min(2, len(L))); extra += [(f'{k}.wide', p, n, box(b, 1.35), i, (box(b, 1.35, G.choice([-.16, .16])) if G.random() < .5 else box(b, 1.35 / 1.16)) if j == 0 else None) for j, (k, p, n, b) in enumerate(pick)]
X = render([(k, n, w or b) for k, _, n, b, _, w in extra]); num = {k: i for i, L in enumerate(B, 1) for k, *_ in L}
for k, p, n, b, i, w in [(k, p, n, b, num.get(k, 0), None) for k, p, n, b in J] + extra:
    im = R.get(k) if k in R else X.get(k)
    if im is None: continue
    write(k, n, b, im); made[k] = dict(part=p['id'], photo=n, model=stamp, what=p.get('what', ''), batch=i, box=b, stage='shape' if a.big else 'full'); w and ctl.append(k)
save(f'.control_{out}.json', ctl); json.dump(dict(model=stamp, file=a.model, pairs=made), open(path(out, 'pairs.json'), 'w'), indent=1); save(f'{out}/done.json', dict(pictures={k: dict(big=v[0], small=v[1]) for k, v in keep.items()}, everywhere=dict(big=[] if B else E[0], small=[] if B else E[1])))
for i in range(1, len(B) + 1): open(path(out, f'parts_{i}.txt'), 'w').write(('STAGE: SHAPE. Lettering, symbols, grain, wear and fine parts are not made yet: do not list them. Judge outline, place, size and form.\n' if a.big else 'STAGE: FULL. Everything counts.\n') + '\n'.join(f'{k}: {v["what"]}' for k, v in sorted(made.items()) if v['batch'] == i) + '\n' + (''.join(f'\nAn earlier review said of the whole model: {t}. If it still holds, say so under everywhere.' for t in E[0]) + '\n' if i == 1 and E[0] else ''))
print(f'{len(J)} pictures in {out}/, {len(keep)} unchanged and already fine.', f'Start {len(B)} FRESH reviewer{"s, all at once" if len(B) > 1 else ""}: give each references/reviewer.md, this folder and its number (1{f" to {len(B)}" if len(B) > 1 else ""}). Do not judge the pictures yourself or say what you fixed' if B else 'Nothing to review again: run gate.py')
