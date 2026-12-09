"""EP055 lab: synthetic telescope skies with (or without) one hidden moving object.

Each sky = 24 frames of 128x128 px, like a tiny patch of a survey visited 24 times.
- ~180 static stars (Gaussian PSF, sigma 1.2 px), flux spread over 3 decades
- sky background 100 + Gaussian noise sigma 1
- per-frame pointing jitter up to +-0.6 px (given in offsets.csv, like a WCS solution)
- 3 cosmic-ray hits per frame (single bright pixels, 15-60 counts)
- optional moving object, linear motion, speed 0.3-0.9 px/frame
  per-frame matched-filter SNR: bright = 4.0, faint = 2.5 (stacked over 24 frames ~ 20 / 12)

usage: python make_sky.py <out_dir> <kind: bright|faint|empty> <seed>
writes frames.npy (float32, 24x128x128), offsets.csv, times.csv, and truth.json (kept OUT of the agent's folder)
"""
import json, os, sys
import numpy as np

N, H, W, PSF, NOISE, BG = 24, 128, 128, 1.2, 1.0, 100.0
SNR = {"bright": 4.0, "faint": 2.5, "empty": 0.0}


def gauss(img, x, y, amp, s=PSF):
    r = int(4 * s) + 1
    x0, y0 = int(round(x)), int(round(y))
    ya, yb, xa, xb = max(0, y0 - r), min(H, y0 + r + 1), max(0, x0 - r), min(W, x0 + r + 1)
    if ya >= yb or xa >= xb:
        return
    ys, xs = np.mgrid[ya:yb, xa:xb]
    img[ys, xs] += amp * np.exp(-((xs - x) ** 2 + (ys - y) ** 2) / (2 * s * s))


def make(kind, seed):
    rng = np.random.default_rng(seed)
    nstar = rng.integers(160, 200)
    sx, sy = rng.uniform(-5, W + 5, nstar), rng.uniform(-5, H + 5, nstar)
    samp = 10 ** rng.uniform(0.3, 3.3, nstar)          # peak 2 .. 2000 counts
    offs = rng.uniform(-0.6, 0.6, (N, 2))              # frame i sees sky shifted by (dx, dy)
    offs[0] = 0
    times = np.arange(N, dtype=float)                  # one visit per unit time
    truth = {"kind": kind, "seed": seed, "snr_per_frame": SNR[kind]}
    if kind != "empty":
        ang = rng.uniform(0, 2 * np.pi)
        spd = rng.uniform(0.3, 0.9)
        vx, vy = spd * np.cos(ang), spd * np.sin(ang)
        # keep the whole track inside 12..116 px
        for _ in range(1000):
            x0, y0 = rng.uniform(12, 116, 2)
            if 12 < x0 + vx * (N - 1) < 116 and 12 < y0 + vy * (N - 1) < 116:
                break
        amp = SNR[kind] * NOISE / (PSF * np.sqrt(np.pi))
        truth.update(x0=float(x0), y0=float(y0), vx=float(vx), vy=float(vy), peak=float(amp))
    frames = np.empty((N, H, W), np.float32)
    for i in range(N):
        img = np.full((H, W), BG) + rng.normal(0, NOISE, (H, W))
        dx, dy = offs[i]
        for x, y, a in zip(sx, sy, samp):
            gauss(img, x + dx, y + dy, a)
        if kind != "empty":
            gauss(img, truth["x0"] + truth["vx"] * times[i] + dx, truth["y0"] + truth["vy"] * times[i] + dy, truth["peak"])
        for _ in range(3):
            img[rng.integers(0, H), rng.integers(0, W)] += rng.uniform(15, 60)
        frames[i] = img
    return frames, offs, times, truth


if __name__ == "__main__":
    out, kind, seed = sys.argv[1], sys.argv[2], int(sys.argv[3])
    os.makedirs(out, exist_ok=True)
    frames, offs, times, truth = make(kind, seed)
    np.save(os.path.join(out, "frames.npy"), frames)
    with open(os.path.join(out, "offsets.csv"), "w") as f:
        f.write("frame,dx,dy\n")
        for i, (dx, dy) in enumerate(offs):
            f.write(f"{i},{dx:.4f},{dy:.4f}\n")
    with open(os.path.join(out, "times.csv"), "w") as f:
        f.write("frame,t\n")
        for i, t in enumerate(times):
            f.write(f"{i},{t:.1f}\n")
    json.dump(truth, open(os.path.join(out, "..", f"truth_{os.path.basename(out)}.json"), "w"), indent=1)
    print(json.dumps(truth))
