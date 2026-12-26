"""EP089 synthetic silent clips with exact, known impact times.
scene(kind, seed) -> dict(events=[t...], draw=fn(t)->PIL.Image, desc=str)
All clips are DUR seconds; frames are rendered directly at any time t, so we know the truth to the microsecond."""
import math, random
from PIL import Image, ImageDraw

W, H = 384, 216
DUR = 6.0
G = 9.81
BG = (238, 236, 230)
INK = (30, 30, 34)

def canvas():
    im = Image.new("RGB", (W, H), BG); return im, ImageDraw.Draw(im)

# ---------------------------------------------------------------- ball
def ball(seed):
    r = random.Random(seed)
    h0 = r.uniform(0.9, 1.3); e = r.uniform(0.62, 0.78); t0 = r.uniform(0.3, 0.9); vx = r.uniform(0.18, 0.32)
    ground = 196; scale = 130.0; rad = 10
    ev = []; t = t0 + math.sqrt(2 * h0 / G); v = math.sqrt(2 * G * h0)
    segs = [(t0, t, "fall", h0)]  # (start, end, type, param)
    while t < DUR - 0.05:
        ev.append(t); dt = 2 * v * e / G; v *= e
        if dt < 0.15: break
        segs.append((t, t + dt, "arc", v)); t += dt
    rest = ev[-1]
    def y_of(tt):
        if tt < t0: return h0
        for a, b, kind, p in segs:
            if a <= tt < b:
                if kind == "fall": return h0 - 0.5 * G * (tt - a) ** 2
                return p * (tt - a) - 0.5 * G * (tt - a) ** 2
        return 0.0
    def draw(tt):
        im, d = canvas()
        d.rectangle([0, ground, W, H], fill=(120, 110, 100))
        x = 40 + vx * scale * max(0.0, min(tt, rest + 0.0) - t0) if tt >= t0 else 40
        y = ground - rad - y_of(tt) * scale
        d.rectangle([20, ground - rad - h0 * scale - 14, 70, ground - rad - h0 * scale - 8], fill=(90, 90, 96))  # ledge
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(214, 60, 50), outline=INK)
        return im
    return dict(events=ev, draw=draw, desc="a red ball rolls off a ledge and bounces on the floor",
                what="every moment the ball hits the floor (each bounce)")

# ---------------------------------------------------------------- footsteps
def steps(seed):
    r = random.Random(seed)
    ground = 190; swing = 0.32
    ev = []; t = r.uniform(0.35, 0.7)
    while t < DUR - 0.25:
        ev.append(t); t += r.uniform(0.42, 0.78)
    # foot k lands at ev[k]; alternate feet; each foot lifts at ev[k]-swing
    pos = {0: [], 1: []}
    for k, te in enumerate(ev): pos[k % 2].append(te)
    stride = 46
    def foot_state(f, tt):
        lands = pos[f]; n_before = sum(1 for te in lands if te <= tt)
        base = 30 + f * 20 + n_before * 2 * stride
        for te in lands:
            if te - swing <= tt < te:
                u = (tt - (te - swing)) / swing
                return base + 2 * stride * u, 26 * math.sin(math.pi * u) ** 0.8
        return base, 0.0
    def draw(tt):
        im, d = canvas()
        d.rectangle([0, ground, W, H], fill=(120, 110, 100))
        f0 = foot_state(0, tt); f1 = foot_state(1, tt)
        hipx = (f0[0] + f1[0]) / 2 + 8; hipy = ground - 70
        off = -max(0, hipx - W * 0.55)
        for (fx, fh) in (f0, f1):
            fx += off; fy = ground - fh
            d.line([hipx + off, hipy, fx, fy - 6], fill=INK, width=5)
            d.rectangle([fx - 6, fy - 8, fx + 16, fy], fill=(40, 70, 160))
        d.line([hipx + off, hipy, hipx + off, hipy - 55], fill=INK, width=6)
        d.ellipse([hipx + off - 12, hipy - 82, hipx + off + 12, hipy - 58], fill=(230, 200, 170), outline=INK)
        return im
    return dict(events=ev, draw=draw, desc="a person walks across the floor (side view)",
                what="every footstep: each moment a shoe lands on the floor")

# ---------------------------------------------------------------- drops
def drops(seed):
    r = random.Random(seed)
    table = 170; scale = 120.0
    n = r.randint(4, 5)
    while True:
        rel = sorted(r.uniform(0.2, DUR - 1.2) for _ in range(n))
        hs = [r.uniform(0.25, 1.1) for _ in range(n)]
        imp = [a + math.sqrt(2 * h / G) for a, h in zip(rel, hs)]
        s = sorted(imp)
        if all(b - a > 0.3 for a, b in zip(s, s[1:])) and s[-1] < DUR - 0.2 and all(table - h * scale > 12 for h in hs): break
    xs = [40 + i * (300 / (n - 1)) for i in range(n)]
    order = list(range(n)); r.shuffle(order)
    def draw(tt):
        im, d = canvas()
        d.rectangle([10, table, W - 10, table + 10], fill=(140, 100, 60)); d.rectangle([20, table + 10, 30, H], fill=(140, 100, 60)); d.rectangle([W - 30, table + 10, W - 20, H], fill=(140, 100, 60))
        d.line([0, 4, W, 4], fill=(90, 90, 96), width=3)
        for i in range(n):
            k = order[i]; x = xs[i]; h = hs[k]; a = rel[k]; ti = imp[k]
            if tt < a: hh = h
            elif tt < ti: hh = h - 0.5 * G * (tt - a) ** 2
            else: hh = 0
            y = table - hh * scale
            if tt < a: d.line([x, 4, x, y - 20], fill=(90, 90, 96), width=1)
            d.rectangle([x - 12, y - 20, x + 12, y], fill=(60, 140, 90) if i % 2 else (200, 150, 40), outline=INK)
        return im
    return dict(events=sorted(imp), draw=draw, desc="boxes hang on strings above a table; each string is cut at some moment and the box falls onto the table",
                what="every moment a box hits the table")

# ---------------------------------------------------------------- hammer
def hammer(seed):
    r = random.Random(seed)
    ev = []; t = r.uniform(0.6, 1.0)
    while t < DUR - 0.3:
        ev.append(t); t += r.uniform(0.55, 1.4)
    lift, down = 0.35, 0.14
    px, py = 120, 150; L = 120; nail_x = px + L
    def angle(tt):
        # 0 = horizontal (head on nail), positive = raised
        for te in ev:
            if te - down <= tt < te:
                u = (tt - (te - down)) / down; return 70 * (1 - u * u)
            if te - down - lift <= tt < te - down:
                u = (tt - (te - down - lift)) / lift; return 22 + 48 * (0.5 - 0.5 * math.cos(math.pi * u))
            if te <= tt < te + 0.15: return 22 * (tt - te) / 0.15
        # rest between strikes: slightly raised
        return 22.0
    def draw(tt):
        im, d = canvas()
        d.rectangle([nail_x - 40, 172, nail_x + 60, H], fill=(150, 110, 70))
        hits = sum(1 for te in ev if te <= tt); top = 150 + min(hits, 8) * 2.5
        d.rectangle([nail_x - 2, top, nail_x + 2, 172], fill=(120, 120, 128)); d.rectangle([nail_x - 6, top - 3, nail_x + 6, top], fill=(120, 120, 128))
        a = math.radians(angle(tt)); hx = px + L * math.cos(a); hy = top - 3 - 9 - L * math.sin(a) + (py - (150 - 3 - 9)) * 0
        bx, by = px, top - 12 + 0
        hx = bx + L * math.cos(a); hy = by - L * math.sin(a)
        d.line([bx - 30 * math.cos(a), by + 30 * math.sin(a), hx, hy], fill=(130, 90, 50), width=6)
        # head perpendicular to handle
        nx, ny = math.sin(a), math.cos(a)
        d.polygon([(hx - 10 * math.cos(a) - 12 * nx, hy + 10 * math.sin(a) - 12 * ny), (hx + 10 * math.cos(a) - 12 * nx, hy - 10 * math.sin(a) - 12 * ny),
                   (hx + 10 * math.cos(a) + 12 * nx, hy - 10 * math.sin(a) + 12 * ny), (hx - 10 * math.cos(a) + 12 * nx, hy + 10 * math.sin(a) + 12 * ny)], fill=(70, 70, 80))
        return im
    return dict(events=ev, draw=draw, desc="a hammer swings down onto a nail several times",
                what="every moment the hammer head hits the nail")

KINDS = dict(ball=ball, steps=steps, drops=drops, hammer=hammer)
def scene(kind, seed): return KINDS[kind](seed)

# ---------------------------------------------------------------- v2 scenes (after the pilot: motion with random easing, so contact can't be read off a formula)
def walk(seed):
    r = random.Random(seed)
    ground = 190; stride = 46
    ev = []; t = r.uniform(0.45, 0.8)
    while t < DUR - 0.25:
        ev.append(t); t += r.uniform(0.42, 0.8)
    prm = [dict(sw=r.uniform(0.22, 0.42), px=r.uniform(0.55, 1.9), pz=r.uniform(0.5, 1.6), hz=r.uniform(16, 32)) for _ in ev]
    pos = {0: [], 1: []}
    for k, te in enumerate(ev): pos[k % 2].append((te, prm[k]))
    def foot_state(f, tt):
        n_before = sum(1 for te, _ in pos[f] if te <= tt)
        base = 30 + f * 20 + n_before * 2 * stride
        for te, p in pos[f]:
            if te - p["sw"] <= tt < te:
                u = (tt - (te - p["sw"])) / p["sw"]
                return base + 2 * stride * u ** p["px"], p["hz"] * math.sin(math.pi * u ** p["pz"]) ** 0.8
        return base, 0.0
    def draw(tt):
        im, d = canvas()
        d.rectangle([0, ground, W, H], fill=(120, 110, 100))
        f0 = foot_state(0, tt); f1 = foot_state(1, tt)
        hipx = (f0[0] + f1[0]) / 2 + 8; hipy = ground - 70
        off = -max(0, hipx - W * 0.55)
        for (fx, fh) in (f0, f1):
            fx += off; fy = ground - fh
            d.line([hipx + off, hipy, fx, fy - 6], fill=INK, width=5)
            d.rectangle([fx - 6, fy - 8, fx + 16, fy], fill=(40, 70, 160))
        d.line([hipx + off, hipy, hipx + off, hipy - 55], fill=INK, width=6)
        d.ellipse([hipx + off - 12, hipy - 82, hipx + off + 12, hipy - 58], fill=(230, 200, 170), outline=INK)
        return im
    return dict(events=ev, draw=draw, desc="a person walks across the floor (side view)",
                what="every footstep: each moment a shoe lands on the floor")

def hammer2(seed):
    r = random.Random(seed)
    ev = []; t = r.uniform(0.7, 1.1)
    while t < DUR - 0.3:
        ev.append(t); t += r.uniform(0.6, 1.4)
    prm = [dict(lift=r.uniform(0.25, 0.45), down=r.uniform(0.07, 0.2), top=r.uniform(50, 80), p=r.uniform(1.3, 3.5)) for _ in ev]
    px, L = 120, 120; nail_x = px + L
    def angle(tt):
        for te, q in zip(ev, prm):
            if te - q["down"] <= tt < te:
                u = (tt - (te - q["down"])) / q["down"]; return q["top"] * (1 - u ** q["p"])
            if te - q["down"] - q["lift"] <= tt < te - q["down"]:
                u = (tt - (te - q["down"] - q["lift"])) / q["lift"]; return 22 + (q["top"] - 22) * (0.5 - 0.5 * math.cos(math.pi * u))
            if te <= tt < te + 0.15: return 22 * (tt - te) / 0.15
        return 22.0
    def draw(tt):
        im, d = canvas()
        d.rectangle([nail_x - 40, 172, nail_x + 60, H], fill=(150, 110, 70))
        hits = sum(1 for te in ev if te <= tt); top = 150 + min(hits, 8) * 2.5
        d.rectangle([nail_x - 2, top, nail_x + 2, 172], fill=(120, 120, 128)); d.rectangle([nail_x - 6, top - 3, nail_x + 6, top], fill=(120, 120, 128))
        a = math.radians(angle(tt)); bx, by = px, top - 12
        hx = bx + L * math.cos(a); hy = by - L * math.sin(a)
        d.line([bx - 30 * math.cos(a), by + 30 * math.sin(a), hx, hy], fill=(130, 90, 50), width=6)
        nx, ny = math.sin(a), math.cos(a)
        d.polygon([(hx - 10 * math.cos(a) - 12 * nx, hy + 10 * math.sin(a) - 12 * ny), (hx + 10 * math.cos(a) - 12 * nx, hy - 10 * math.sin(a) - 12 * ny),
                   (hx + 10 * math.cos(a) + 12 * nx, hy - 10 * math.sin(a) + 12 * ny), (hx - 10 * math.cos(a) + 12 * nx, hy + 10 * math.sin(a) + 12 * ny)], fill=(70, 70, 80))
        return im
    return dict(events=ev, draw=draw, desc="a hammer swings down onto a nail several times",
                what="every moment the hammer head hits the nail")

def lamp(seed):
    """control: a wall switch flips instantly; nothing moves before it, so between two frames the moment is unknowable"""
    r = random.Random(seed)
    ev = []; t = r.uniform(0.4, 1.0)
    while t < DUR - 0.3:
        ev.append(t); t += r.uniform(0.5, 1.5)
    def draw(tt):
        on = sum(1 for te in ev if te <= tt) % 2 == 1
        im, d = canvas()
        if not on: d.rectangle([0, 0, W, H], fill=(70, 70, 76))
        d.line([250, 0, 250, 60], fill=INK, width=2)
        d.ellipse([232, 60, 268, 96], fill=(255, 230, 120) if on else (150, 150, 140), outline=INK)
        d.rectangle([90, 100, 120, 150], fill=(220, 220, 215), outline=INK)
        d.rectangle([100, 108 if on else 126, 110, 124 if on else 142], fill=INK)
        return im
    return dict(events=ev, draw=draw, desc="a room with a ceiling lamp and a wall switch; the switch is flipped several times",
                what="every click of the switch: each moment the light turns on or off")

KINDS.update(walk=walk, hammer2=hammer2, lamp=lamp)
