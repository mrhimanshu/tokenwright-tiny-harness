"""crisp 3x copies of the clips for the video: assets/seq/<kind>_<frame>.png at 15 fps (0..6 s) and assets/f2/<kind>_<k>.png (the 2 fps frames Claude saw)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenes
from PIL import Image, ImageDraw
S = 3
class SD:
    def __init__(self, d): self.d = d
    def _p(self, xy):
        if isinstance(xy[0], (tuple, list)): return [(x * S, y * S) for x, y in xy]
        return [v * S for v in xy]
    def rectangle(self, xy, **k): self.d.rectangle(self._p(xy), **({**k, "width": k.get("width", 1) * S} if "outline" in k else k))
    def ellipse(self, xy, **k): self.d.ellipse(self._p(xy), **({**k, "width": k.get("width", 1) * S} if "outline" in k else k))
    def line(self, xy, **k): self.d.line(self._p(xy), **{**k, "width": k.get("width", 1) * S})
    def polygon(self, xy, **k): self.d.polygon(self._p(xy), **k)
def canvas():
    im = Image.new("RGB", (scenes.W * S, scenes.H * S), scenes.BG); return im, SD(ImageDraw.Draw(im))
scenes.canvas = canvas
EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ("seq", "f2"): os.makedirs(os.path.join(EP, "assets", d), exist_ok=True)
for kind in ["ball", "drops", "walk", "hammer2", "lamp"]:
    s = scenes.scene(kind, 1)
    for f in range(90): s["draw"](f / 15).save(os.path.join(EP, "assets", "seq", f"{kind}_{f:03d}.jpg"), quality=88)
    for k in range(12): s["draw"](k / 2).save(os.path.join(EP, "assets", "f2", f"{kind}_{k:02d}.jpg"), quality=88)
    print(kind, [round(e, 3) for e in s["events"]])
