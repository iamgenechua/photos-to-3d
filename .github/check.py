"""Cheap checks: scripts parse, SKILL.md has its header, every file the guides point to exists."""
import ast, json, pathlib, re, sys
root = pathlib.Path(__file__).resolve().parent.parent; S = root / 'skills/photos-to-3d'; bad = []
for f in S.glob('scripts/*.py'):
    try: ast.parse(f.read_text())
    except SyntaxError as e: bad.append(f'{f.name}: {e}')
head = S.joinpath('SKILL.md').read_text().split('---')[1]
if 'name: photos-to-3d' not in head or 'description:' not in head: bad.append('SKILL.md header')
if len(re.search(r'description: (.*)', head)[1]) > 1024: bad.append('description over 1024 characters')
names = {f.name for f in S.rglob('*')}
for f in [S / 'SKILL.md', *S.glob('references/*.md')]:
    t = f.read_text()
    bad += [f'{f.name}: no {p}' for p in re.findall(r'`((?:references|scripts|examples)/[\w./-]+)`', t) if not (S / p).exists()]
    bad += [f'{f.name}: no {p}' for p in re.findall(r'\$S/([\w./-]+\.(?:py|sh|js|mjs))', t) if not (S / 'scripts' / p).exists()]
for f in root.glob('.claude-plugin/*.json'): json.loads(f.read_text())
print('\n'.join(bad) or 'ok'); sys.exit(bool(bad))
