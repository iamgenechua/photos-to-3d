"""Reads what the reviewers wrote. Used by pairs.py and gate.py, nothing to run here.
<out>/pairs.json pictures and their batch, <out>/review_<batch>.json one per reviewer, <out>/done.json verdicts carried over for pictures that did not change, .control_<out>.json altered pictures."""
from camlib import *
def get(p): return load(p) if os.path.exists(path(p)) else None
def split(v):
    """one entry -> (big, small). A bare list or an old-style "pass": false counts as big"""
    if isinstance(v, dict): return (list(v['big']) if 'big' in v else list(v.get('differences') or ['failed']) if not v.get('pass', True) else []), list(v.get('small', []))
    return list(v or []), []
def read(out):
    """-> verdicts {picture: (big, small)}, whole-model faults (big, small), {batch: why it does not count}"""
    P, ctl, D = get(f'{out}/pairs.json'), set(get(f'.control_{out}.json') or []), get(f'{out}/done.json') or {}; V = {k: split(v) for k, v in D.get('pictures', {}).items()}; E = split(D.get('everywhere')); no = {}
    for b in sorted({p['batch'] for p in P['pairs'].values() if p['batch']}):
        f = f'{out}/review_{b}.json'; mine = [k for k, p in P['pairs'].items() if p['batch'] == b]
        if not os.path.exists(path(f)) or os.path.getmtime(path(f)) < os.path.getmtime(path(out, 'pairs.json')): no[b] = 'not reviewed yet'; continue
        try: R = load(f); S = {k: split(v) for k, v in R['pictures'].items()}
        except Exception as e: no[b] = f'{f} cannot be read ({e})'; continue
        miss = [k for k in mine if k not in S]; fooled = [k for k in mine if k in ctl and k in S and not S[k][0]]
        if miss: no[b] = f'no verdict for {miss[:4]}'; continue
        if fooled: no[b] = 'passed a picture that was altered on purpose, so this review is worth nothing: use a new reviewer for this batch'; continue
        V.update({k: S[k] for k in mine if k not in ctl}); e = split(R.get('everywhere')); E = (E[0] + e[0], E[1] + e[1])
    return V, E, no
