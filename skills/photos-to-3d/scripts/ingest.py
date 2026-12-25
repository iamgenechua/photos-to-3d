"""ingest.py <folder of photos> : copies photos upright into photos/, writes photos.json (size, lens, focal px, time) and gridded contact sheets.
Originals are only read. Handles JPG, PNG and HEIC (HEIC needs a Mac). Names lose spaces and an IMG_ prefix."""
import sys, os, re, subprocess, tempfile
from camlib import *
from PIL import Image, ImageOps
from concurrent.futures import ThreadPoolExecutor
src = os.path.expanduser(sys.argv[1]); os.makedirs(path('photos'), exist_ok=True)
files = sorted(f for f in os.listdir(src) if re.search(r'\.(jpe?g|png|heic|heif)$', f, re.I) and not f.startswith('.'))
def one(f):
    n = re.sub(r'[^A-Za-z0-9_-]+', '_', re.sub(r'^IMG[_ ]?', '', os.path.splitext(f)[0], flags=re.I)); p = os.path.join(src, f); tmp = None
    if re.search(r'hei[cf]$', f, re.I): tmp = tempfile.mktemp('.jpg'); subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '95', p, '--out', tmp], check=True, capture_output=True); p = tmp
    im = Image.open(p); ex = im.getexif(); sub = ex.get_ifd(0x8769); up = ImageOps.exif_transpose(im).convert('RGB'); e2 = up.getexif(); e2[0x0112] = 1
    f35 = sub.get(41989) or 0; f = f35 / 43.267 * float(np.hypot(*up.size)) if f35 else 1.2 * max(up.size)   # 35 mm equivalent is by diagonal
    out = path('photos', n + '.jpg'); up.save(out, quality=97, subsampling=0, exif=e2, icc_profile=im.info.get('icc_profile'))
    if tmp: os.remove(tmp)
    return n, dict(file=f, w=up.width, h=up.height, f=round(f, 1), f_known=bool(f35), lens=f"{float(sub.get(37386) or 0):.2f}mm x{f35} {max(up.size)}", time=str(sub.get(36867) or ''), exposure=float(sub.get(33434) or 0))
with ThreadPoolExecutor(6) as e: L = list(e.map(one, files))
if len({n for n, _ in L}) < len(L): sys.exit('two photos end up with the same name: rename one')
D = dict(L); save('photos.json', D); print(len(D), 'photos')
for l in sorted({d['lens'] for d in D.values()}): g = [n for n in D if D[n]['lens'] == l]; print(f'  lens {l}: {len(g)}', g if len(g) < 12 else f'{g[0]}..{g[-1]}')
if any(not d['f_known'] for d in D.values()): print('  NO focal length in:', [n for n in D if not D[n]['f_known']], '(edited or sent through a chat app? ask for originals)')
ns = sorted(D); os.makedirs(path('sheets'), exist_ok=True)
for k in range(0, len(ns), 30):
    g = ns[k:k + 30]
    with ThreadPoolExecutor(6) as e: ims = list(e.map(lambda n: photo(n, 300 / max(D[n]['w'], D[n]['h'])), g))
    sheet(ims, 6, path(f'sheets/photos_{k // 30}.jpg'), g, (300, 300))
