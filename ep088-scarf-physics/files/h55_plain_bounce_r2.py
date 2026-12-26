import numpy as np


def simulate(h0: float, e: float, t_end: float, dt: float = 0.001) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, y): samples every dt from 0 to t_end inclusive; y = height above the floor in metres.

    The motion is computed analytically, phase by phase, rather than with a
    numerical integrator, so bounce heights (h_k = e**(2k) * h0) and impact
    times are exact to floating-point precision.
    """
    h0 = float(h0)
    e = float(e)
    t_end = float(t_end)
    dt = float(dt)

    if h0 < 0:
        raise ValueError("h0 must be non-negative")
    if not (0.0 <= e <= 1.0):
        raise ValueError("e must lie in [0, 1]")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")
    if dt <= 0:
        raise ValueError("dt must be positive")

    g = 9.81
    n = int(np.floor(t_end / dt + 1e-9)) + 1
    t = np.arange(n, dtype=float) * dt

    if h0 == 0.0:
        return t, np.zeros(n)

    # Phase description: each phase starts at time starts[k] with height ys[k]
    # and upward velocity vs[k]; y(t) = ys + vs*(t-s) - g/2*(t-s)^2.
    t1 = np.sqrt(2.0 * h0 / g)   # time of first impact
    v0 = g * t1                  # impact speed (= sqrt(2 g h0))

    starts = [0.0]
    ys = [h0]
    vs = [0.0]                   # initial release from rest

    tau = t1                     # current impact time
    u = e * v0                   # rebound speed after first impact
    while tau <= t_end:
        starts.append(tau)
        ys.append(0.0)
        flight = 2.0 * u / g
        if flight <= 1e-12:      # ball has effectively come to rest on the floor
            vs.append(0.0)
            break
        vs.append(u)
        tau += flight            # next impact
        u *= e

    starts_arr = np.asarray(starts, dtype=float)
    ys_arr = np.asarray(ys, dtype=float)
    vs_arr = np.asarray(vs, dtype=float)

    idx = np.searchsorted(starts_arr, t, side="right") - 1
    idx = np.clip(idx, 0, len(starts_arr) - 1)
    s = t - starts_arr[idx]
    y = ys_arr[idx] + vs_arr[idx] * s - 0.5 * g * s * s
    y = np.maximum(y, 0.0)       # remove tiny negative round-off at impacts

    return t, y
