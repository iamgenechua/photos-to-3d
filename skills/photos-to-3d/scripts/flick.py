"""flick.py <video> <start s> <seconds> [out.png] [--hide x0,y0,x1,y1 ...] : real flicker check for turntables and films.
Lines both neighbours up with each frame first, then counts spots that differ from both in the same direction. A plain frame difference is swamped by camera movement and misses surfaces fighting for the same depth.
--hide on-screen words and counters. A few px a frame is clean, 100+ is worth a look; thin moving lines also score high, so open the map before deciding."""
import argparse
from camlib import *
A = argparse.ArgumentParser(); A.add_argument('video'); A.add_argument('start', type=float); A.add_argument('secs', type=float); A.add_argument('out', nargs='?'); A.add_argument('--hide', nargs='*', default=[]); a = A.parse_args(); c = cv2.VideoCapture(a.video); fps = c.get(cv2.CAP_PROP_FPS); s0 = int(a.start * fps); c.set(cv2.CAP_PROP_POS_FRAMES, s0); F = []
while len(F) < a.secs * fps:
    ok, f = c.read()
    if not ok: break
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    for h in a.hide: x0, y0, x1, y1 = map(int, h.split(',')); g[y0:y1, x0:x1] = 13
    F.append(g)
def H(p, q):
    k = cv2.goodFeaturesToTrack(p, 500, .01, 8)
    if k is None or len(k) < 12: return np.eye(3)
    r, s, _ = cv2.calcOpticalFlowPyrLK(p, q, k, None, winSize=(31, 31)); s = s.ravel() > 0; m = cv2.findHomography(k[s], r[s], cv2.RANSAC, 1.)[0] if s.sum() > 12 else None; return np.eye(3) if m is None else m
R = []; best = (-1, 0, None); E3, E2 = np.ones((3, 3)), np.ones((2, 2))
for i in range(1, len(F) - 1, 2):
    q = F[i]; w = [cv2.warpPerspective(p, H(p, q), q.shape[::-1]).astype(np.int16) for p in (F[i - 1], F[i + 1])]; lo, hi = np.minimum(*w), np.maximum(*w); k = q.astype(np.int16)
    m = np.maximum(cv2.erode(np.maximum(k - cv2.dilate(hi, E3), 0).astype(np.uint8), E2), cv2.erode(np.maximum(cv2.erode(lo, E3) - k, 0).astype(np.uint8), E2)); v = int((m > 12).sum()); R.append(v)
    if v > best[0]: best = (v, (s0 + i) / fps, m)
print(f'{a.video} from {a.start}s: median {np.median(R):.0f} flickering px a frame, worst {best[0]} at {best[1]:.2f}s')
if a.out: cv2.imwrite(a.out, np.clip(best[2].astype(int) * 5, 0, 255).astype(np.uint8))
