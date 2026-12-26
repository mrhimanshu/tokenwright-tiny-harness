import math

import numpy as np

G = 9.81  # m/s^2


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.

    h0: drop height in metres (>= 0)
    e:  coefficient of restitution (0 <= e <= 1)
    dt: output sampling interval only; it does not affect accuracy.
    If t_end is not a multiple of dt, the last sample is the last multiple
    of dt before t_end.
    """
    if not all(math.isfinite(x) for x in (h0, e, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if h0 < 0:
        raise ValueError("h0 must be >= 0")
    if not 0 <= e <= 1:
        raise ValueError("e must be between 0 and 1")
    if t_end < 0:
        raise ValueError("t_end must be >= 0")
    if dt <= 0:
        raise ValueError("dt must be > 0")

    # Sample times; the tolerance protects against t_end/dt landing just below an integer.
    ratio = t_end / dt
    nearest = round(ratio)
    if math.isclose(ratio, nearest, rel_tol=1e-9, abs_tol=1e-9):
        n = nearest
        t = np.arange(n + 1) * dt
        if n > 0:
            t[-1] = t_end
    else:
        n = math.floor(ratio)
        t = np.arange(n + 1) * dt

    y = np.zeros_like(t)
    if h0 == 0:
        return t, y

    # Initial drop, up to the first impact.
    t1 = math.sqrt(2 * h0 / G)
    falling = t < t1
    y[falling] = h0 - 0.5 * G * t[falling] ** 2

    if e == 0:
        return t, np.maximum(y, 0.0)

    # After the first impact, flight k (k = 0, 1, ...) has launch speed
    # G*t1*e^(k+1) and duration 2*t1*e^(k+1).
    idx = np.flatnonzero(~falling)
    s = t[idx] - t1            # time since first impact
    first = 2 * t1 * e         # duration of flight 0

    if e == 1:
        k = np.floor(s / first)
        start = k * first
        v = np.full_like(s, G * t1)
    else:
        # Flight durations form a geometric series with a finite sum, so the
        # ball comes to rest at a finite time; y stays 0 from then on.
        with np.errstate(over="ignore", divide="ignore"):
            q = s * (1 - e) / first
        moving = q < 1
        idx, s, q = idx[moving], s[moving], q[moving]
        log_e = math.log(e)
        k = np.floor(np.log1p(-q) / log_e)
        start = first * (-np.expm1(k * log_e)) / (1 - e)
        v = G * t1 * np.exp((k + 1) * log_e)

    tau = s - start            # time since the most recent bounce
    y[idx] = v * tau - 0.5 * G * tau ** 2

    # Remove tiny negative values from rounding at the instant of impact.
    return t, np.maximum(y, 0.0)
