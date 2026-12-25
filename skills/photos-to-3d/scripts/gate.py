"""gate.py cameras | shape | parts | web  [--tol MM] [--no-repeats] [--tied "how"] [--go-on "why"] : may this stage be left? Prints what fails and exits 1. Every line looks at evidence on disk and its age, so changing the model or cameras after a check makes that check fail again.
cameras  before measuring or modelling. Needs proof.json: {"led":{"5642":[x,y],"5661":[x,y],"5690":[x,y]}, ...} = 3+ sharp spots NOT used to solve the cameras, each clicked in 3+ photos, spread out to the corners of the object: a camera can be right in the middle and 3 mm off at an edge. Photos of the object turned over must share a spot with the rest (a side wall both see), or say how you checked with --tied.
shape    before lettering, wear and fine parts. Needs sizes.json: {"width":{"model":340.8,"real":340,"source":"shop listing"}, ...} ("real":null with a "source" saying why when nothing is published) and a review of the parts marked "big" (pairs.py --big).
parts    before the web version or showing it as finished. Every line of parts.json built and passed by the reviewer, or a guess / left-out with a note.
web      before handing over: the finished page reviewed the same way (pairs.py --web).
Only big faults from the review stop you. Small ones are kept in leftovers.json: fix them together at the end, or list them for the owner.
--go-on "why"  leave the stage with faults open, after two review rounds or when the owner wants it sooner. They are written down as open, and you must tell the owner.
A pass means these checks found nothing. The owner still decides whether it looks right."""
import argparse, hashlib, time
from camlib import *
from reviews import read, get
A = argparse.ArgumentParser(); A.add_argument('stage', choices=['cameras', 'shape', 'parts', 'web']); A.add_argument('--tol', type=float); A.add_argument('--no-repeats', action='store_true'); A.add_argument('--tied', default=''); A.add_argument('--go-on', default=''); a = A.parse_args(); bad, good, small = [], [], []
def say(ok, yes, no): (good if ok else bad).append(yes if ok else no); return ok
age = lambda p: os.path.getmtime(path(p)) if os.path.exists(path(p)) else 0
def cameras():
    if not say(age('cams.json'), 'cams.json is there', 'no cams.json'): return
    cs, PH = Cams(), get('photos.json') or {}; N = cs.names; say(len(N) >= 6, f'{len(N)} trusted photos', f'only {len(N)} trusted photos'); Z = {n: cs.p[n]['f'] / PH[n]['f'] for n in N if n in PH}; by = {}; [by.setdefault(cs.p[n].get('lens', '?'), []).append(z) for n, z in Z.items()]; mid = {l: float(np.median(z)) for l, z in by.items()}
    lens = [f'{l}: {z:.2f}' for l, z in mid.items() if abs(z - 1) > .085]; say(not lens, 'each lens close to its EXIF zoom', f'a lens more than 8% from EXIF means the whole solve is wrong: {lens}'); far = [f'{n} ({z:.2f})' for n, z in Z.items() if abs(z / mid[cs.p[n].get('lens', '?')] - 1) > .1]      # scan-route photos wander a few percent each, that is normal
    say(not far, 'no photo far from its own lens', f'zoom more than 10% from other photos of the same lens, drop them: {far[:8]}'); z0 = [n for n in N if 0 <= cs.p[n].get('err', 1) < .02]; say(not z0, 'no collapsed solves', f'error of 0.0 means a collapsed solve: {z0}'); few = [n for n in N if cs.p[n].get('n', 99) < 6]; say(not few, 'enough matches in every photo', f'too few matches: {few}')
    au = max([age(f'sheets/{f}') for f in (os.listdir(path('sheets')) if os.path.isdir(path('sheets')) else []) if f.startswith('audit')], default=0); say(au > age('cams.json'), 'outlines drawn since the last solve', 'run audit.py and LOOK at the sheets: none made since cams.json last changed')
    if not a.no_repeats: s = get('shiftcheck.json'); say(s is not None and age('shiftcheck.json') > age('cams.json') and not set(s['suspect']) & set(N), 'no photo sits a whole repeat sideways', 'run shiftcheck.py after the last solve and drop its suspects, or pass --no-repeats if nothing on the object repeats')
    P = get('proof.json') or {}; E = []; size = np.median([np.linalg.norm(cs.center(n) - cs.center(m)) for n in N for m in N if n != m] or [1])
    for k, v in P.items():
        v = {n: np.array(u, float) for n, u in v.items() if n in cs}
        if len(v) < 3: continue
        for n in v:      # place the spot from the other photos, see where it lands in this one
            L = [cs.ray(u, m) for m, u in v.items() if m != n]; Q = [np.eye(3) - np.outer(d, d) for _, d in L]; X = np.linalg.solve(sum(Q), sum(q @ C for q, (C, _) in zip(Q, L))); c = cs.p[n]; z = (c['R'] @ X + c['t'])[2]; px = np.linalg.norm(cs.proj(X, n) - v[n]); E.append((px * z / c['f'], px, k, n))
    k3 = len({e[2] for e in E}); wide = 0.; sets = []
    for v in P.values():      # photos that share a spot hang together; two sets that never do can each be right alone and wrong together
        m = {n for n in v if n in cs}; hit = [s for s in sets if s & m]; sets = [s for s in sets if not s & m] + [m.union(*hit)]
    sets = [sorted(s) for s in sets if len(s) > 2]; say(len(sets) < 2 or a.tied, f'photo groups tied together{": " + a.tied if a.tied else ""}', f'{len(sets)} photo groups share no spot, so one can be the wrong size or height and still pass: {[s[:4] for s in sets]}. Click a spot both groups see, or compare the outline of a known size in both and pass --tied "how"')
    for n in N:
        q = np.array([v[n] for v in P.values() if n in v], float)
        if len(q) > 1: wide = max(wide, float(np.linalg.norm(np.ptp(q, 0)) / np.hypot(cs.p[n]['w'], cs.p[n]['h'])))
    if not say(k3 >= 3, f'{k3} unused spots checked', f'proof.json needs 3 spots not used in the solve, each clicked in 3+ trusted photos ({k3} usable now)'): return
    say(wide > .35, 'spots are spread out', f'the unused spots sit close together (over {wide:.0%} of the picture at most): add some near the far corners')
    tol = a.tol or (.8 if cs.unit == 'mm' else size * .004); med = float(np.median([e[0] for e in E])); w = sorted(E, reverse=True)[:3]; u = cs.unit
    say(med <= tol, f'unused spots land {med:.2f} {u} off (middle value)', f'unused spots land {med:.2f} {u} off, limit {tol:.2f}'); off = [f'{k} in {n}: {d:.2f} {u}, {p:.0f}px' for d, p, k, n in w if d > tol * 3]; say(not off, f'worst {w[0][0]:.2f} {u} ({w[0][2]} in {w[0][3]})', f'far off, wrong click or wrong camera: {off}')
def review(out, want):
    P = get(f'{out}/pairs.json')
    if not say(P is not None, 'pictures for the reviewer exist', f'no {out}/pairs.json: run pairs.py'): return
    m = P['file']; now = hashlib.md5(open(path(m), 'rb').read()).hexdigest() if age(m) else ''
    if not say(P['model'] == now, f'pictures show the current {m}', f'the pictures are of an older {m}: run pairs.py again (unchanged ones keep their verdict)'): return
    V, E, no = read(out); [bad.append(f'reviewer {b}: {w}') for b, w in no.items()]; bad.extend(f'everywhere: {t}' for t in E[0]); small.extend(f'everywhere: {t}' for t in E[1]); ctl = get(f'.control_{out}.json') or []; ok = 0
    for p in want:
        ks = [k for k, v in P['pairs'].items() if v['part'] == p['id'] and k not in ctl]
        if not ks: bad.append(f"{p['id']}: never compared with a photo"); continue
        f = [f"{k}: {'; '.join(V[k][0])}" for k in ks if k in V and V[k][0]]; bad.extend(f); small.extend(f"{k}: {'; '.join(V[k][1])}" for k in ks if k in V and V[k][1]); ok += not f and all(k in V for k in ks)
    good.append(f'{ok} of {len(want)} parts have no big fault')
PT = get('parts.json') or []
if a.stage == 'cameras': cameras()
elif say(bool(PT), f'{len(PT)} parts listed', 'no parts.json: list every part first (format in pairs.py)'):
    if a.stage == 'shape':
        S = get('sizes.json') or {}; say(S, f'{len(S)} sizes checked', 'no sizes.json'); [say(v.get('source') and (v['real'] is None or abs(v['model'] / v['real'] - 1) < .025), f'{k} fits its real size' if v['real'] else f'{k}: nothing published', f"{k}: model {v['model']}, real {v['real']}, source {v.get('source')}") for k, v in S.items()]
        big = [p for p in PT if p.get('big')]; say(big, f'{len(big)} main shapes', 'mark the main shapes "big": true in parts.json') and review('review', big)
    else:
        left = [p['id'] for p in PT if p.get('state', 'todo') == 'todo']; say(not left, 'nothing left to do', f'still to build: {left}'); mute = [p['id'] for p in PT if p.get('state') in ('guess', 'left-out') and not p.get('note')]; say(not mute, 'guesses explained', f'guess or left out without a note: {mute}'); built = [p for p in PT if p.get('state') == 'built']
        review('review' if a.stage == 'parts' else 'review_web', built if a.stage == 'parts' else [p for p in built if p.get('photos')]); g = [f"{p['id']} ({p['note']})" for p in PT if p.get('state') in ('guess', 'left-out') and p.get('note')]; g and print('tell the owner:', '; '.join(g))
G = get('gates.json') or {}; G[a.stage] = dict(passed=not bad, at=time.strftime('%Y-%m-%d %H:%M'), failing=bad, went_on=a.go_on if bad else ''); save('gates.json', G)
if a.stage != 'cameras': LO = get('leftovers.json') or {}; LO[a.stage] = dict(open=bad if a.go_on else [], small=small); save('leftovers.json', LO)
print('\n'.join(['  ok    ' + g for g in good] + ['  FAIL  ' + b for b in bad])); small and print(f'  {len(small)} pictures with small faults, in leftovers.json')
if bad and a.go_on: print(f'{a.stage}: GOING ON with {len(bad)} open ({a.go_on}). This is not a pass: tell the owner what is open'); sys.exit(0)
print(f'{a.stage}:', f'STOP, {len(bad)} to fix' if bad else 'PASSED'); sys.exit(bool(bad))
