import math

import numpy as np

G = 9.81  # gravitational acceleration, m/s^2


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.

    dt is only the output sampling interval. Bounce times and speeds are computed
    from the exact projectile equations, so accuracy does not depend on dt.
    """
    if not (math.isfinite(h0) and h0 >= 0):
        raise ValueError("h0 must be finite and >= 0")
    if not 0 <= e <= 1:
        raise ValueError("e must be between 0 and 1")
    if not (math.isfinite(t_end) and t_end >= 0):
        raise ValueError("t_end must be finite and >= 0")
    if not (math.isfinite(dt) and dt > 0):
        raise ValueError("dt must be finite and > 0")

    # Uniform sample times; the tolerance absorbs rounding in t_end / dt.
    ratio = t_end / dt
    n = round(ratio)
    if not math.isclose(ratio, n, rel_tol=1e-9, abs_tol=1e-9):
        n = math.floor(ratio)
    t = np.arange(n + 1) * dt

    # Each flight segment has a start time, start height and upward start speed.
    # The first segment is the initial drop from rest.
    t_fall = math.sqrt(2 * h0 / G)
    starts, heights, speeds = [0.0], [h0], [0.0]

    t_hit = t_fall
    v = e * G * t_fall  # rebound speed after the first impact
    t_last = max(t_end, float(t[-1]))
    while t_hit <= t_last:
        flight = 2 * v / G
        at_rest = flight <= 1e-12 * t_fall
        starts.append(t_hit)
        heights.append(0.0)
        speeds.append(0.0 if at_rest else v)
        if at_rest:
            # Infinitely many bounces fit in a finite time when e < 1.
            # The remaining ones are negligible, so the ball stays on the floor.
            break
        t_hit += flight
        v *= e

    # Evaluate each sample using the segment that contains it.
    i = np.searchsorted(starts, t, side="right") - 1
    tau = t - np.asarray(starts)[i]
    y = np.asarray(heights)[i] + tau * (np.asarray(speeds)[i] - 0.5 * G * tau)

    # Removes rounding errors at impact and holds the resting ball at y = 0.
    return t, np.maximum(y, 0.0)
