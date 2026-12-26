import sys; from PIL import Image, ImageDraw
from scenes import scene, KINDS, W, H
out = Image.new("RGB", (W*6, H*4), "white")
for row, k in enumerate(["walk","hammer2","lamp","drops"]):
    s = scene(k, 1); print(k, [round(e,3) for e in s["events"]])
    ts = [0.2, s["events"][0]-0.1, s["events"][0]-0.02, s["events"][0]+0.01, s["events"][1]-0.15, 5.5]
    for c, t in enumerate(ts):
        im = s["draw"](t); ImageDraw.Draw(im).text((4,4), f"{k} t={t:.2f}", fill="black"); out.paste(im, (c*W, row*H))
out.save("/tmp/ep089_preview.png")
