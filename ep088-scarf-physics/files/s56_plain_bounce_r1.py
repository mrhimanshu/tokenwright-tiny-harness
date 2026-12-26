"""Exact (closed-form) simulation of a point ball bouncing on a hard floor."""

import numpy as np

G = 9.81  # m/s^2


def _sample_times(t_end: float, dt: float) -> np.ndarray:
    """Times 0, dt, 2*dt, ... with t_end always included as the last sample.

    If t_end is not a whole multiple of dt, the final interval is shorter.
    """
    ratio = t_end / dt
    nearest = round(ratio)
    if abs(ratio - nearest) <= 1e-9 * max(1.0, ratio):
        t = np.arange(nearest + 1) * dt
        t[-1] = t_end
    else:
        t = np.append(np.arange(int(np.floor(ratio)) + 1) * dt, t_end)
    return t


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive.

    y is the height above the floor in metres.

    h0    : drop height in metres (>= 0), released from rest
    e     : coefficient of restitution (0 <= e <= 1)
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

    t1 = np.sqrt(2.0 * h0 / G)  # time of first impact

    # Initial fall
    falling = t <= t1
    y[falling] = h0 - 0.5 * G * t[falling] ** 2

    after = ~falling
    tau = t[after] - t1  # time since first impact

    if e == 0:
        pass  # the ball stays on the floor

    elif e == 1:
        # Perfectly elastic: identical flights of duration 2*t1 forever
        period = 2.0 * t1
        d = np.mod(tau, period)
        y[after] = 0.5 * G * d * (period - d)

    else:
        log_e = np.log(e)
        # Total duration of all the bounces after the first impact
        total = 2.0 * t1 * e / (1.0 - e)
        moving = tau < total
        tau_m = tau[moving]

        # k = number of completed flights since the first impact.
        # Flight k+1 starts at total * (1 - e**k).
        k = np.floor(np.log1p(-tau_m / total) / log_e)
        start = total * -np.expm1(k * log_e)
        duration = 2.0 * t1 * np.exp((k + 1.0) * log_e)
        d = np.clip(tau_m - start, 0.0, duration)

        heights = np.zeros_like(tau)
        heights[moving] = 0.5 * G * d * (duration - d)
        y[after] = heights

    # Remove tiny negative values caused by floating-point rounding
    np.maximum(y, 0.0, out=y)
    return t, y
