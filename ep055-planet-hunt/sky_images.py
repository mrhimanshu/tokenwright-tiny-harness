"""Render real lab data as PNGs for the video (assets/sky_*.png). Run with the lab venv."""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__))
from baseline import prep

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)


def save(a, name, lo, hi, scale=5, gamma=0.6, tint=(1, 1, 1)):
    x = np.clip((a - lo) / (hi - lo), 0, 1) ** gamma
    rgb = np.stack([x * t for t in tint], -1)
    im = Image.fromarray((rgb * 255).astype(np.uint8)).resize((a.shape[1] * scale, a.shape[0] * scale), Image.NEAREST)
    im.save(os.path.join(OUT, name))


def stack_along(mf, vx, vy):
    n, H, W = mf.shape
    acc = np.zeros((H, W))
    for i in range(n):
        acc += ndimage.shift(mf[i], (-vy * i, -vx * i), order=1, mode="constant")
    return acc / np.sqrt(n)


sky = sys.argv[1] if len(sys.argv) > 1 else "faint_1"
d = f"skies/{sky}"
t = json.load(open(f"skies/truth_{sky}.json"))
fr = np.load(f"{d}/frames.npy")
save(fr[0], f"sky_{sky}_raw.png", 100, 900, gamma=0.45)                       # what the telescope sees
mf = prep(d)
save(mf[0], f"sky_{sky}_diff.png", 0.5, 4.5, gamma=1.0)                         # one frame, stars removed: just noise
if "vx" in t:
    st = stack_along(mf, t["vx"], t["vy"])
    save(st, f"sky_{sky}_stack.png", 2.5, 8, gamma=1.0)                       # stacked along the right path: a dot
    st2 = stack_along(mf, -t["vy"], t["vx"])
    save(st2, f"sky_{sky}_wrong.png", 2.5, 8, gamma=1.0)                      # wrong path: nothing
    print("stack peak", round(float(st.max()), 2), "at", np.unravel_index(st.argmax(), st.shape))
# 24-frame strip of the raw cutout around the object (for the "can you see it?" beat)

# extra: stack along an arbitrary claimed path:  python sky_images.py <sky> <vx> <vy> <name>
if len(sys.argv) == 5:
    vx, vy, name = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    st = stack_along(mf, vx, vy)
    save(st, f"sky_{sky}_{name}.png", float(__import__("os").environ.get("LO", 2.5)), float(__import__("os").environ.get("HI", 8)), gamma=1.0)
    print(name, "peak", round(float(st.max()), 2), "at", np.unravel_index(st.argmax(), st.shape))
