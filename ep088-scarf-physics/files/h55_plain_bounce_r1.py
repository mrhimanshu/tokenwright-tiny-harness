import numpy as np

G = 9.81  # m/s^2


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.

    The motion is computed analytically segment by segment (free fall, then each
    ballistic flight between floor impacts), so bounce heights and timing are exact
    up to floating-point rounding. Impacts reset the speed to e times the impact speed.
    dt is the output sampling interval.
    """
    h0 = float(h0)
    e = float(e)
    t_end = float(t_end)
    dt = float(dt)

    if h0 < 0:
        raise ValueError("h0 must be non-negative")
    if e < 0:
        raise ValueError("e must be non-negative")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")
    if dt <= 0:
        raise ValueError("dt must be positive")

    n = int(np.floor(t_end / dt + 1e-9)) + 1
    t = np.arange(n) * dt
    y = np.zeros(n)

    # Initial free fall from rest at h0.
    t_fall = np.sqrt(2.0 * h0 / G)
    m = t <= t_fall
    tf = t[m]
    y[m] = h0 - 0.5 * G * tf * tf
    y[m] = np.maximum(y[m], 0.0)

    v_impact = np.sqrt(2.0 * G * h0)  # impact speed of first drop
    seg_start = t_fall                # time of the first floor impact
    u = e * v_impact                  # launch speed after first impact

    # Ballistic flights after each impact.
    while seg_start <= t_end:
        if u < 1e-12:
            # Ball has effectively come to rest on the floor; y stays 0.
            break
        D = 2.0 * u / G  # flight duration (up and back down)
        m = (t >= seg_start) & (t <= seg_start + D)
        tau = t[m] - seg_start
        yy = u * tau - 0.5 * G * tau * tau
        y[m] = np.maximum(yy, 0.0)
        seg_start += D
        u *= e

    return t, y
