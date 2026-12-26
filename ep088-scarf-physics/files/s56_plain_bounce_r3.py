"""Exact simulation of a point ball bouncing vertically on a hard floor.

No air resistance. At each impact the speed is multiplied by e.
The trajectory is evaluated analytically, so there is no integration error
and the result at a given time does not depend on dt.
"""

import math

import numpy as np

G = 9.81  # m/s^2


def _sample_times(t_end: float, dt: float) -> np.ndarray:
    """Times 0, dt, 2*dt, ..., ending exactly at t_end.

    If t_end is not a multiple of dt, the final interval is shorter than dt.
    """
    ratio = t_end / dt
    nearest = round(ratio)
    if math.isclose(ratio, nearest, rel_tol=1e-9, abs_tol=1e-9):
        t = np.arange(nearest + 1, dtype=float) * dt
        t[-1] = t_end
    else:
        t = np.arange(math.floor(ratio) + 1, dtype=float) * dt
        t = np.append(t, t_end)
    return t


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive.

    h0    : drop height in metres (>= 0), released from rest
    e     : coefficient of restitution (0 <= e <= 1)
    t_end : final time in seconds (>= 0)
    dt    : output sampling interval in seconds (> 0)

    y is the height above the floor in metres.
    """
    if not (math.isfinite(h0) and h0 >= 0):
        raise ValueError("h0 must be finite and non-negative")
    if not 0 <= e <= 1:
        raise ValueError("e must be between 0 and 1")
    if not (math.isfinite(t_end) and t_end >= 0):
        raise ValueError("t_end must be finite and non-negative")
    if not (math.isfinite(dt) and dt > 0):
        raise ValueError("dt must be finite and positive")

    t = _sample_times(float(t_end), float(dt))
    y = np.zeros_like(t)

    if h0 == 0:
        return t, y

    t0 = math.sqrt(2.0 * h0 / G)  # time of first impact

    # Initial fall
    falling = t <= t0
    y[falling] = h0 - 0.5 * G * t[falling] ** 2

    if e == 0:
        return t, np.maximum(y, 0.0)

    after = np.flatnonzero(~falling)
    tau = t[after] - t0  # time since first impact

    if e == 1:
        flight = 2.0 * t0
        s = np.mod(tau, flight)  # time since the latest impact
    else:
        log_e = math.log(e)
        # Flight n (n = 1, 2, ...) lasts 2*t0*e**n and begins at
        # tau = 2*t0*e*(1 - e**(n-1))/(1 - e).
        # x is the fraction of the total bouncing time that has elapsed.
        x = tau * (1.0 - e) / (2.0 * t0 * e)

        # For x >= 1 the ball has come to rest, and y stays zero.
        moving = x < 1.0
        after, tau, x = after[moving], tau[moving], x[moving]

        k = np.floor(np.log1p(-x) / log_e)  # k = n - 1
        start = 2.0 * t0 * e * (-np.expm1(k * log_e)) / (1.0 - e)
        flight = 2.0 * t0 * np.exp((k + 1.0) * log_e)
        s = tau - start

    y[after] = 0.5 * G * s * (flight - s)

    # Remove tiny negative values caused by rounding at impact instants
    return t, np.maximum(y, 0.0)
