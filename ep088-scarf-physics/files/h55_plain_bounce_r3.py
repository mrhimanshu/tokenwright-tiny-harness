import numpy as np


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.
    dt is the output sampling interval; use any internal method you like.

    The motion is solved analytically segment by segment: each free flight is a
    parabola with exact flight time 2u/g, and each bounce multiplies the launch
    speed by e. Samples are then evaluated exactly on these parabolas, so bounce
    heights and bounce times are not subject to integration error.
    """
    g = 9.81

    if dt <= 0:
        raise ValueError("dt must be positive")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")
    if h0 < 0:
        raise ValueError("h0 must be non-negative")
    if e < 0:
        raise ValueError("e must be non-negative")

    # Output time grid: 0, dt, 2dt, ... up to and including t_end (within float tolerance)
    n = int(np.floor(t_end / dt + 1e-9)) + 1
    t = np.arange(n, dtype=float) * dt

    y = np.zeros(n, dtype=float)

    # Initial free fall from rest at h0 until first impact
    t1 = np.sqrt(2.0 * h0 / g)          # first impact time
    v1 = g * t1                          # impact speed (= sqrt(2 g h0))

    i_fall_end = np.searchsorted(t, t1, side="right")
    y[:i_fall_end] = np.maximum(h0 - 0.5 * g * t[:i_fall_end] ** 2, 0.0)

    # Bounce chain: after impact with speed v, launch speed is u = e*v.
    # Flight from tb lasts T = 2u/g and lands with speed u, so the next
    # launch speed is e*u.
    tb = t1
    u = e * v1
    while u > 0.0 and tb < t_end:
        # Stop once the rebound is physically negligible (height < 1e-15 m)
        if u * u / (2.0 * g) < 1e-15:
            break

        T = 2.0 * u / g
        i0 = np.searchsorted(t, tb, side="right")
        i1 = np.searchsorted(t, tb + T, side="right")
        if i1 > i0:
            s = t[i0:i1] - tb
            y[i0:i1] = np.maximum(u * s - 0.5 * g * s * s, 0.0)

        tb += T
        u *= e

    return t, y
