"""sdf.py <ink.png> <out.png> <out width> [--range 4] : black-on-white artwork -> distance field for print that stays sharp at any zoom.
Draw the artwork large (3-5x the output). R = signed distance (128 is the edge), G = plain coverage for when the print is tiny on screen.
Store lossless: even "near lossless" webp or avif makes letter edges jagged. In the page: linear colour space, sample outside any if()."""
import argparse, sys
from camlib import *
A = argparse.ArgumentParser(); A.add_argument('ink'); A.add_argument('out'); A.add_argument('width', type=int); A.add_argument('--range', type=float, default=4); a = A.parse_args(); g = cv2.imread(a.ink, 0); k = a.width / g.shape[1]
if k > .5: sys.exit(f'artwork is only {1 / k:.1f}x the output: draw it at least 2x larger, 4x is better')
m = (g < 128).astype(np.uint8); d = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5); wh = (a.width, round(g.shape[0] * k)); d = cv2.resize(cv2.GaussianBlur(d, (0, 0), .35 / k), wh, interpolation=cv2.INTER_AREA) * k; c = cv2.resize(255 - g, wh, interpolation=cv2.INTER_AREA); cv2.imwrite(a.out, np.dstack([np.zeros_like(c), c, np.clip(128 + d * 127 / a.range, 0, 255).astype(np.uint8)])); print('wrote', a.out, wh, f'edge range +-{a.range} px')
