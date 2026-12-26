import math

import numpy as np


def _universal(s, beta):
    """Return U0..U3, the universal Kepler functions of s (ds = dt / r)."""
    s = np.asarray(s, dtype=float)
    z = beta * s * s
    small = np.abs(z) < 1.0

    # Series for small arguments (avoids cancellation, handles beta == 0).
    zs = np.where(small, z, 0.0)
    c2 = np.zeros_like(s)
    c3 = np.zeros_like(s)
    for k in range(11, -1, -1):
        c2 = 1.0 / math.factorial(2 * k + 2) - zs * c2
        c3 = 1.0 / math.factorial(2 * k + 3) - zs * c3
    u0 = 1.0 - zs * c2
    u1 = s * (1.0 - zs * c3)
    u2 = s * s * c2
    u3 = s * s * s * c3

    if beta != 0.0 and not np.all(small):
        q = math.sqrt(abs(beta))
        x = np.where(small, 0.0, q * s)
        if beta > 0.0:
            b0, b1 = np.cos(x), np.sin(x) / q
            b2 = 2.0 * np.sin(0.5 * x) ** 2 / beta
        else:
            b0, b1 = np.cosh(x), np.sinh(x) / q
            b2 = 2.0 * np.sinh(0.5 * x) ** 2 / -beta
        b3 = (s - b1) / beta
        u0 = np.where(small, u0, b0)
        u1 = np.where(small, u1, b1)
        u2 = np.where(small, u2, b2)
        u3 = np.where(small, u3, b3)
    return u0, u1, u2, u3


def simulate(
    r0: tuple[float, float],
    v0: tuple[float, float],
    GM: float,
    t_end: float,
    dt: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive.

    pos and vel have shape (len(t), 2). The exact Kepler solution is evaluated
    independently at each sample, so there is no accumulated integration error.
    If t_end is not a multiple of dt, the last sample is the last multiple
    of dt before t_end.
    """
    p0 = np.array(r0, dtype=float)
    w0 = np.array(v0, dtype=float)
    if p0.shape != (2,) or w0.shape != (2,):
        raise ValueError("r0 and v0 must each have two components")
    if not (np.all(np.isfinite(p0)) and np.all(np.isfinite(w0))):
        raise ValueError("r0 and v0 must be finite")
    if not (math.isfinite(GM) and GM > 0):
        raise ValueError("GM must be positive and finite")
    if not (math.isfinite(dt) and dt > 0):
        raise ValueError("dt must be positive and finite")
    if not (math.isfinite(t_end) and t_end >= 0):
        raise ValueError("t_end must be non-negative and finite")
    r = math.hypot(p0[0], p0[1])
    if r == 0.0:
        raise ValueError("the planet cannot start at the star's position")

    # Sample times; the tolerance absorbs rounding in t_end / dt.
    ratio = t_end / dt
    n = math.floor(ratio * (1.0 + 1e-12) + 1e-9)
    t = np.arange(n + 1) * float(dt)
    if n > 0 and abs(ratio - n) <= 1e-9 + 1e-12 * ratio:
        t[-1] = t_end
    if n == 0:
        return t, p0[None, :].copy(), w0[None, :].copy()

    eta = float(p0 @ w0)
    beta = 2.0 * GM / r - float(w0 @ w0)  # > 0 for bound orbits

    def time_and_radius(s):
        u0, u1, u2, u3 = _universal(s, beta)
        return r * u1 + eta * u2 + GM * u3, r * u0 + eta * u1 + GM * u2

    # Bound orbits repeat exactly, so reduce time to a single period.
    tau = t
    period = math.inf
    if beta > 0.0:
        q = math.sqrt(beta)
        period = 2.0 * math.pi * GM / beta / q
    if period <= t[-1]:
        tau = np.fmod(t, period)
        s_max = 2.0 * math.pi / q
    else:
        s_max = float(t[-1]) / r
        if beta != 0.0:
            s_max = min(s_max, 1.0 / math.sqrt(abs(beta)))
        while float(time_and_radius(s_max)[0]) < t[-1]:
            s_max *= 2.0

    # Solve time(s) = tau: table lookup, then Newton guarded by bisection.
    grid = np.linspace(0.0, s_max, 2049)
    grid_t = np.maximum.accumulate(time_and_radius(grid)[0])
    s = np.interp(tau, grid_t, grid)
    lo = np.zeros_like(s)
    hi = np.full_like(s, s_max)
    tiny = np.finfo(float).tiny
    for _ in range(100):
        ts, rs = time_and_radius(s)
        err = ts - tau
        lo = np.where(err <= 0.0, s, lo)
        hi = np.where(err >= 0.0, s, hi)
        with np.errstate(over="ignore", invalid="ignore"):
            new = s - err / np.maximum(rs, tiny)
        ok = (new >= lo) & (new <= hi)
        new = np.where(ok, new, 0.5 * (lo + hi))
        done = np.all(np.abs(new - s) <= 1e-12 * np.abs(new))
        s = new
        if done:
            break

    # Lagrange coefficients give the state directly from the initial state.
    u0, u1, u2, _ = _universal(s, beta)
    rad = np.maximum(r * u0 + eta * u1 + GM * u2, 1e-15 * r)
    f = 1.0 - GM * u2 / r
    g = r * u1 + eta * u2
    fdot = -GM * u1 / (rad * r)
    gdot = 1.0 - GM * u2 / rad

    pos = f[:, None] * p0 + g[:, None] * w0
    vel = fdot[:, None] * p0 + gdot[:, None] * w0
    return t, pos, vel
