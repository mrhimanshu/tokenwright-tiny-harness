"""Exact simulation of a point ball bouncing on a hard floor (no air resistance).

First impact:       t1 = sqrt(2 * h0 / g)
Bounce n (n >= 1):  duration T_n = 2 * t1 * e**n, peak height h0 * e**(2n)
Start of bounce n:  S_n = t1 + 2 * t1 * e * (1 - e**(n-1)) / (1 - e)
Ball at rest:       t >= t1 * (1 + e) / (1 - e)   (for e < 1)
"""

import numpy as np

G = 9.81  # m/s^2


def _sample_times(t_end: float, dt: float) -> np.ndarray:
    """Times 0, dt, 2*dt, ... with t_end always included as the last sample.

    If t_end is not a whole multiple of dt, the final interval is shorter than dt.
    """
    steps = t_end / dt
    nearest = round(steps)
    if abs(steps - nearest) <= 1e-9 * max(1.0, steps):
        t = np.arange(nearest + 1, dtype=float) * dt
        t[-1] = t_end  # remove floating-point drift at the endpoint
    else:
        t = np.arange(int(np.floor(steps)) + 1, dtype=float) * dt
        t = np.append(t, t_end)
    return t


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.

    h0    : drop height in metres (>= 0), released from rest
    e     : coefficient of restitution, 0 <= e <= 1
    t_end : final time in seconds (>= 0)
    dt    : output sampling interval in seconds (> 0)
    """
    if not all(np.isfinite(v) for v in (h0, e, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if h0 < 0:
        raise ValueError("h0 must be non-negative")
    if not 0 <= e <= 1:
        raise ValueError("e must be between 0 and 1")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")
    if dt <= 0:
        raise ValueError("dt must be positive")

    t = _sample_times(float(t_end), float(dt))
    y = np.zeros_like(t)

    if h0 == 0:
        return t, y

    t1 = np.sqrt(2.0 * h0 / G)

    # Initial free fall
    falling = t <= t1
    y[falling] = h0 - 0.5 * G * t[falling] ** 2

    # A perfectly inelastic ball stays on the floor after the first impact
    if e > 0:
        after = np.flatnonzero(~falling)
        tau = t[after] - t1  # time since the first impact

        if e == 1:
            period = 2.0 * t1
            s = np.mod(tau, period)  # time since the latest impact
            duration = np.full_like(s, period)
        else:
            log_e = np.log(e)
            # Fraction of the total post-impact bouncing time that has elapsed
            fraction = tau * (1.0 - e) / (2.0 * t1 * e)
            moving = fraction < 1.0  # otherwise the ball is at rest
            after, tau, fraction = after[moving], tau[moving], fraction[moving]

            # Number of completed bounces since the first impact
            k = np.floor(np.log1p(-fraction) / log_e)
            start = 2.0 * t1 * e * (-np.expm1(k * log_e)) / (1.0 - e)
            s = tau - start
            duration = 2.0 * t1 * np.exp((k + 1.0) * log_e)

        y[after] = 0.5 * G * s * (duration - s)

    # Remove tiny negative values caused by rounding at impact instants
    np.maximum(y, 0.0, out=y)
    return t, y
