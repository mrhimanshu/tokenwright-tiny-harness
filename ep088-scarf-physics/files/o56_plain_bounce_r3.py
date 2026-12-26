import math

import numpy as np

G = 9.81  # gravitational acceleration, m/s^2


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.
    dt is the output sampling interval; the motion itself is evaluated exactly.

    If t_end is not a whole multiple of dt, the last sample is the final
    multiple of dt before t_end, so the spacing stays uniform.
    """
    if not (math.isfinite(h0) and h0 >= 0):
        raise ValueError("h0 must be finite and >= 0")
    if not 0 <= e <= 1:
        raise ValueError("e must be between 0 and 1")
    if not (math.isfinite(t_end) and t_end >= 0):
        raise ValueError("t_end must be finite and >= 0")
    if not (math.isfinite(dt) and dt > 0):
        raise ValueError("dt must be finite and > 0")

    # Sample times; tolerate rounding in t_end / dt (e.g. 0.3 / 0.1).
    ratio = t_end / dt
    n = round(ratio)
    whole = math.isclose(ratio, n, rel_tol=1e-9, abs_tol=1e-9)
    if not whole:
        n = math.floor(ratio)
    t = np.arange(n + 1) * dt
    if whole:
        t[-1] = t_end

    y = np.zeros_like(t)
    if h0 == 0:
        return t, y

    t1 = math.sqrt(2 * h0 / G)  # time of first impact
    v0 = math.sqrt(2 * G * h0)  # speed at first impact

    # Initial fall from rest.
    falling = t < t1
    y[falling] = h0 - 0.5 * G * t[falling] ** 2

    if e == 0:
        return t, np.maximum(y, 0.0)  # no rebound

    # Flight k (k = 0 follows the first impact) has launch speed
    # v0*e**(k+1) and duration 2*t1*e**(k+1).
    if e == 1:
        flying = ~falling
        s = t[flying] - t1
        k = np.floor(s / (2 * t1))
        start = 2 * t1 * k
        v = np.full_like(s, v0)
    else:
        # Infinitely many bounces finish in a finite time; then it is at rest.
        loss = 1 - e
        log_e = math.log1p(-loss)
        total = 2 * t1 * e / loss  # total duration of all rebounds
        s_all = t - t1
        flying = (~falling) & (s_all < total)
        s = s_all[flying]
        # Invert the geometric series to find which flight each sample is in.
        k = np.floor(np.log1p(-s / total) / log_e)
        start = -total * np.expm1(k * log_e)
        v = v0 * e * np.exp(k * log_e)

    tau = s - start  # time since the latest bounce
    y[flying] = v * tau - 0.5 * G * tau**2

    # Remove tiny negative values caused by rounding at impacts.
    return t, np.maximum(y, 0.0)
