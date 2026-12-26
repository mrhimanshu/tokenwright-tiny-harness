"""usage: python -I draw.py <in.npz> <outprefix> <frames comma list|all> [W H scale]
Draws the scarf (3/4 view) as quads coloured by stretch: blue <=3%, orange ~6%, red >=10%. Pole drawn at the top."""
import sys, numpy as np
from PIL import Image, ImageDraw
d = np.load(sys.argv[1]); P = d["P"]; vs = d["vstretch"]; hs = d["hstretch"]
pref = sys.argv[2]; fr = sys.argv[3]
W, H, S = (int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])) if len(sys.argv) > 6 else (760, 1000, 560)
frames = range(len(P)) if fr == "all" else [int(x) for x in fr.split(",")]
BLUE = np.array([110, 156, 255]); ORG = np.array([242, 163, 58]); RED = np.array([248, 81, 73])
def col(s):
    s = max(0.0, s)
    if s <= .03: return tuple(BLUE)
    if s <= .06: k = (s - .03) / .03; return tuple((BLUE * (1 - k) + ORG * k).astype(int))
    k = min(1, (s - .06) / .04); return tuple((ORG * (1 - k) + RED * k).astype(int))
def proj(p):  # x (wind) goes right-ish, y across, z up
    u = p[..., 1] * 0.85 + p[..., 0] * 0.75; v = -p[..., 2] + p[..., 0] * 0.12 - p[..., 1] * 0.18
    return np.stack([W * 0.18 + u * S, H * 0.08 + v * S], -1)
st = 3
for f in frames:
    im = Image.new("RGB", (W, H), (0, 0, 0)); dr = ImageDraw.Draw(im)
    q = proj(P[f]); R, C = q.shape[:2]
    # cell stretch = max of its 4 edges (use full-res stretch, sampled)
    for i in range(0, R - st, st):
        for j in range(0, C - st, st):
            s = max(vs[f, i:i + st, j:j + st].max() if f < len(vs) else 0, hs[f, i:i + st, j:j + st].max())
            poly = [tuple(q[i, j]), tuple(q[i, j + st]), tuple(q[i + st, j + st]), tuple(q[i + st, j])]
            c = col(float(s)); dr.polygon(poly, fill=tuple(int(x * .55) for x in c), outline=c)
    if "GHOST" in __import__("os").environ:
        g = proj(P[0]); outline = [tuple(x) for x in np.concatenate([g[:, 0], g[-1, :], g[::-1, -1], g[0, ::-1]])]
        dr.line(outline + [outline[0]], fill=(140, 140, 140), width=3)
    a, b = q[0, 0], q[0, -1]; dr.line([tuple(a - (b - a) * .15), tuple(b + (b - a) * .15)], fill=(207, 207, 207), width=8)
    im.save(f"{pref}_{f:03d}.png")
print("drew", len(list(frames)) if fr != "all" else len(P))
