import math

import numpy as np


def _stumpff(z):
    """Stumpff functions c0..c3 of z (array), accurate for any sign of z."""
    c2 = np.empty_like(z)
    c3 = np.empty_like(z)

    small = np.abs(z) < 1.0
    if small.any():
        x = -z[small]
        a = np.zeros_like(x)
        b = np.zeros_like(x)
        for k in range(10, -1, -1):
            a = a * x + 1.0 / math.factorial(2 * k + 2)
            b = b * x + 1.0 / math.factorial(2 * k + 3)
        c2[small] = a
        c3[small] = b

    pos = z >= 1.0
    if pos.any():
        q = np.sqrt(z[pos])
        c2[pos] = 2.0 * (np.sin(0.5 * q) / q) ** 2
        c3[pos] = (q - np.sin(q)) / q**3

    neg = z <= -1.0
    if neg.any():
        q = np.sqrt(-z[neg])
        c2[neg] = 2.0 * (np.sinh(0.5 * q) / q) ** 2
        c3[neg] = (np.sinh(q) - q) / q**3

    return 1.0 - z * c2, 1.0 - z * c3, c2, c3


def _g_functions(beta, s):
    c0, c1, c2, c3 = _stumpff(beta * s * s)
    return c0, s * c1, s * s * c2, s**3 * c3


def _solve_kepler(tau, r, eta, GM, beta, s_unit, period):
    """Solve r*G1 + eta*G2 + GM*G3 = tau for s (where ds = dt / radius)."""

    def time_and_radius(s):
        g0, g1, g2, g3 = _g_functions(beta, s)
        return r * g1 + eta * g2 + GM * g3, r * g0 + eta * g1 + GM * g2

    if period is not None:
        s_max = 2.0 * math.pi / math.sqrt(beta)
        s = tau / period * s_max
    else:
        s_max = s_unit
        t_max = float(tau.max())
        while time_and_radius(np.array([s_max]))[0][0] < t_max:
            s_max *= 2.0
        s = np.full_like(tau, 0.5 * s_max)

    s[tau == 0.0] = 0.0
    lo = np.zeros_like(tau)
    hi = np.full_like(tau, s_max)
    active = np.flatnonzero(tau > 0.0)

    # Newton iteration, safeguarded by bisection (time is monotonic in s).
    for it in range(200):
        if active.size == 0:
            break
        x = s[active]
        time, radius = time_and_radius(x)
        err = time - tau[active]
        below = err < 0.0
        a = np.where(below, x, lo[active])
        b = np.where(below, hi[active], x)
        lo[active] = a
        hi[active] = b

        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            step = err / radius
            new = x - step
        converged = (radius > 0.0) & (np.abs(step) <= 4e-15 * x)
        mid = 0.5 * (a + b)
        inside = (radius > 0.0) & (new > a) & (new < b)
        if it % 10 == 9:
            inside[:] = False  # guarantees the bracket keeps shrinking
        s[active] = np.where(converged | inside, new, mid)
        done = converged | (b - a <= 4e-15 * b)
        active = active[~done]
    return s


def simulate(
    r0: tuple[float, float],
    v0: tuple[float, float],
    GM: float,
    t_end: float,
    dt: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive.

    pos and vel have shape (len(t), 2). If t_end is not a multiple of dt,
    the last sample is the last multiple of dt before t_end.

    Uses the analytic Kepler solution, so dt has no effect on accuracy.
    Handles bound and unbound orbits. A purely radial fall is continued
    through the collision as a bounce (the limit of a very thin ellipse).
    """
    p0 = np.array(r0, dtype=float)
    u0 = np.array(v0, dtype=float)
    GM, t_end, dt = float(GM), float(t_end), float(dt)

    if p0.shape != (2,) or u0.shape != (2,):
        raise ValueError("r0 and v0 must each have two components")
    if not (np.isfinite(p0).all() and np.isfinite(u0).all()
            and all(map(math.isfinite, (GM, t_end, dt)))):
        raise ValueError("all inputs must be finite")
    if dt <= 0.0 or t_end < 0.0 or GM < 0.0:
        raise ValueError("require dt > 0, t_end >= 0 and GM >= 0")
    r = math.hypot(p0[0], p0[1])
    if r == 0.0:
        raise ValueError("the planet cannot start at the star's position")

    # Sample times, tolerating rounding in t_end / dt.
    ratio = t_end / dt
    nearest = round(ratio)
    exact = abs(ratio - nearest) <= 1e-9 * max(1.0, ratio)
    n = nearest if exact else math.floor(ratio)
    t = np.arange(n + 1) * dt
    if exact and n > 0:
        t[-1] = t_end

    if GM == 0.0:  # no gravity: straight line
        return t, p0 + t[:, None] * u0, np.tile(u0, (n + 1, 1))

    v2 = float(u0 @ u0)
    eta = float(p0 @ u0)
    beta = 2.0 * GM / r - v2  # -2 * energy; positive for bound orbits

    period = None
    tau = t
    if beta > 0.0:
        candidate = 2.0 * math.pi * GM / (beta * math.sqrt(beta))
        if math.isfinite(candidate):
            period = candidate
            tau = np.mod(t, period)

    s_unit = 1.0 / math.sqrt(GM / r + v2)
    s = _solve_kepler(tau, r, eta, GM, beta, s_unit, period)

    # Position and velocity as combinations of the initial state.
    _, g1, g2, _ = _g_functions(beta, s)
    f = 1.0 - GM * g2 / r
    g = r * g1 + eta * g2
    pos = f[:, None] * p0 + g[:, None] * u0

    # The floor only matters exactly at a radial collision.
    radius = np.maximum(np.hypot(pos[:, 0], pos[:, 1]), 1e-15 * r)
    fdot = -GM * g1 / (r * radius)
    gdot = 1.0 - GM * g2 / radius
    vel = fdot[:, None] * p0 + gdot[:, None] * u0

    pos[0] = p0
    vel[0] = u0
    return t, pos, vel
