"""Non-AI reference: plain shift-and-stack (what the task needs), to prove every sky is solvable and to
measure how high pure-noise peaks get in an empty sky.

usage: python baseline.py <sky_dir>   -> prints JSON {best_snr, x0, y0, vx, vy, n_trials}
"""
import json, sys
import numpy as np
from scipy import ndimage

PSF = 1.2


def prep(d):
    fr = np.load(f"{d}/frames.npy").astype(np.float64)
    off = np.loadtxt(f"{d}/offsets.csv", delimiter=",", skiprows=1)[:, 1:]
    al = np.stack([ndimage.shift(f, (-dy, -dx), order=3, mode="nearest") for f, (dx, dy) in zip(fr, off)])
    med = np.median(al, axis=0)
    diff = al - med
    sig = 1.4826 * np.median(np.abs(diff - np.median(diff)))
    diff = np.clip(diff, -5 * sig, 5 * sig)                    # kill cosmic rays
    # matched filter in SNR units per frame
    mf = np.stack([ndimage.gaussian_filter(f, PSF) for f in diff])
    # normalise empirically: per-frame std of filtered noise -> 1
    mf /= 1.4826 * np.median(np.abs(mf - np.median(mf)))
    return mf


def search(mf, vmax=1.0, step=0.05):
    """Shift-and-stack over a velocity grid. Zero padding (no wrap-around); only tracks that stay inside the
    frame in all epochs count."""
    n, H, W = mf.shape
    P = int(np.ceil(vmax * (n - 1))) + 1
    pad = np.zeros((n, H + 2 * P, W + 2 * P))
    pad[:, P:P + H, P:P + W] = mf
    best = (-1, None)
    vs = np.round(np.arange(-vmax, vmax + 1e-9, step), 3)
    yy, xx = np.mgrid[0:H, 0:W]
    for vx in vs:
        for vy in vs:
            acc = np.zeros((H, W))
            for i in range(n):
                dy, dx = int(round(vy * i)), int(round(vx * i))
                acc += pad[i, P + dy:P + dy + H, P + dx:P + dx + W]
            acc /= np.sqrt(n)
            xe, ye = xx + vx * (n - 1), yy + vy * (n - 1)
            ok = (xx >= 4) & (xx < W - 4) & (yy >= 4) & (yy < H - 4) & (xe >= 4) & (xe < W - 4) & (ye >= 4) & (ye < H - 4)
            acc[~ok] = 0
            j = np.argmax(acc)
            if acc.flat[j] > best[0]:
                y, x = divmod(j, W)
                best = (float(acc.flat[j]), dict(x0=int(x), y0=int(y), vx=float(vx), vy=float(vy)))
    return best, len(vs) ** 2 * H * W


if __name__ == "__main__":
    mf = prep(sys.argv[1])
    (snr, pos), ntr = search(mf)
    print(json.dumps(dict(best_snr=round(snr, 2), n_trials=ntr, **pos)))
