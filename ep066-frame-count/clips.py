"""EP066 clips: synthetic 10-second videos with a known answer. frame(task, variant, t) -> PIL image 320x240.
Tasks: bounce (count floor hits), spin (direction), flash (brief shape: colour or none), order (4 lights), race (who finishes first)."""
import math, random
from PIL import Image, ImageDraw

W, H, DUR = 320, 240, 10.0
COL = {"red": (230, 60, 60), "green": (60, 200, 90), "blue": (70, 120, 240), "yellow": (240, 210, 50), "magenta": (220, 70, 220), "orange": (245, 140, 40)}
NV = {"bounce": 8, "spin": 8, "flash": 12, "order": 8, "race": 8}
QUESTION = {
    "bounce": "How many times does the ball hit the floor during the clip? Final line: ANSWER: <number>",
    "spin": "The wheel has one red spoke. Is the wheel turning clockwise or counterclockwise? Final line: ANSWER: clockwise or ANSWER: counterclockwise",
    "flash": "Does anything appear only briefly at some point in the clip? If so, what colour is it? Final line: ANSWER: <colour> or ANSWER: none",
    "order": "Four lights (red, green, blue, yellow) each switch on once. In what order do they switch on? Final line: ANSWER: <colour>, <colour>, <colour>, <colour>",
    "race": "Two cars race to the white finish line on the right. Which car crosses the finish line first? Final line: ANSWER: red or ANSWER: blue",
}


def spec(task, v):
    r = random.Random(f"{task}-{v}-66")
    if task == "bounce":
        k = 2 + v % 6 if v < 6 else r.randint(3, 7)
        P = DUR / (k + r.uniform(0.15, 0.85))
        t0 = r.uniform(0.1, P * 0.9)
        hits = [t0 + j * P for j in range(20) if 0.05 < t0 + j * P < DUR - 0.05]
        return dict(P=P, t0=t0, answer=len(hits), hits=hits)
    if task == "spin":
        rates = [0.3, 0.45, 0.55, 0.7, 0.85, 1.05, 1.3, 1.6]
        d = 1 if v % 2 == 0 else -1  # +1 = clockwise on screen
        return dict(rate=rates[v], d=d, a0=r.uniform(0, 360), answer="clockwise" if d == 1 else "counterclockwise")
    if task == "flash":
        if v >= 8:
            return dict(t=None, answer="none")
        c = ["red", "green", "yellow", "magenta", "orange", "blue", "red", "green"][v]
        return dict(t=r.uniform(1.0, 9.0), dur=0.3, colour=c, x=r.randint(60, 260), y=r.randint(50, 190), answer=c)
    if task == "order":
        cols = ["red", "green", "blue", "yellow"]
        order = cols[:]; r.shuffle(order)
        pos = cols[:]; r.shuffle(pos)  # left-to-right placement unrelated to order
        starts, t = [], r.uniform(0.3, 1.2)
        for _ in order:
            starts.append(t); t += r.uniform(1.6, 2.4)
        return dict(order=order, pos=pos, starts=starts, on=1.0, answer=", ".join(order))
    if task == "race":
        # hare (fast, naps), tortoise (steady). Who wins alternates; finish times close (0.3-0.8 s apart)
        hare = r.choice(["red", "blue"]); tort = "blue" if hare == "red" else "red"
        t_tort = r.uniform(7.0, 9.0)
        gap = r.uniform(0.3, 0.8)
        t_hare = t_tort - gap if v % 2 == 0 else t_tort + gap
        nap_start = r.uniform(1.5, 2.5)
        return dict(hare=hare, tort=tort, t_tort=t_tort, t_hare=t_hare, nap_start=nap_start, answer=hare if t_hare < t_tort else tort)


def frame(task, v, t, s=None):
    s = s or spec(task, v)
    im = Image.new("RGB", (W, H), (18, 18, 22)); g = ImageDraw.Draw(im)
    if task == "bounce":
        g.rectangle([0, 205, W, H], fill=(90, 90, 100))
        ph = ((t - s["t0"]) / s["P"]) % 1.0
        hgt = 150 * 4 * ph * (1 - ph)  # parabola between hits
        x = 30 + 260 * t / DUR; y = 205 - 14 - hgt
        g.ellipse([x - 14, y - 14, x + 14, y + 14], fill=(240, 240, 240))
    elif task == "spin":
        cx, cy, R = 160, 120, 90
        g.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(200, 200, 200), width=4)
        g.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=(200, 200, 200))
        a = math.radians(s["a0"] + s["d"] * 360 * s["rate"] * t)
        g.line([cx, cy, cx + R * math.cos(a), cy + R * math.sin(a)], fill=COL["red"], width=8)
    elif task == "flash":
        x = 40 + 240 * (0.5 + 0.5 * math.sin(t * 0.6)); g.rectangle([x - 18, 180, x + 18, 216], fill=(110, 110, 120))
        g.line([0, 220, W, 220], fill=(70, 70, 80), width=2)
        if s["t"] is not None and s["t"] <= t < s["t"] + s["dur"]:
            x, y, c = s["x"], s["y"], COL[s["colour"]]
            pts = [(x + 26 * math.cos(math.radians(90 * i / 1 + 45 * (i % 2)) * 1) * (1 if i % 2 == 0 else 0.45), y + 26 * math.sin(math.radians(45 * i)) * (1 if i % 2 == 0 else 0.45)) for i in range(8)]
            pts = [(x + (26 if i % 2 == 0 else 11) * math.cos(math.radians(45 * i - 90)), y + (26 if i % 2 == 0 else 11) * math.sin(math.radians(45 * i - 90))) for i in range(8)]
            g.polygon(pts, fill=c)
    elif task == "order":
        for i, c in enumerate(s["pos"]):
            cx = 50 + i * 73; cy = 120
            st = s["starts"][s["order"].index(c)]
            on = st <= t < st + s["on"]
            col = COL[c] if on else tuple(int(v * 0.22) for v in COL[c])
            g.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=col, outline=(120, 120, 120), width=2)
    elif task == "race":
        fx = 280
        g.line([fx, 40, fx, 210], fill=(255, 255, 255), width=4)
        for lane, c in enumerate(["red", "blue"]):
            y = 80 + lane * 80
            g.line([0, y + 22, W, y + 22], fill=(60, 60, 70), width=2)
            if c == s["tort"]:
                p = min(1.0, t / s["t_tort"])
            else:  # hare: covers 70% fast by nap_start, naps, then sprints to finish at t_hare
                n0, th = s["nap_start"], s["t_hare"]
                wake = th - 0.9
                if t < n0: p = 0.7 * t / n0
                elif t < wake: p = 0.7
                else: p = min(1.0, 0.7 + 0.3 * (t - wake) / 0.9)
            x = 20 + (fx - 20) * p
            g.rectangle([x - 34, y - 12, x, y + 12], fill=COL[c]); g.ellipse([x - 30, y + 6, x - 20, y + 16], fill=(30, 30, 30)); g.ellipse([x - 14, y + 6, x - 4, y + 16], fill=(30, 30, 30))
    return im


def sample_times(n):
    return [round((i + 0.5) * DUR / n, 3) for i in range(n)]
