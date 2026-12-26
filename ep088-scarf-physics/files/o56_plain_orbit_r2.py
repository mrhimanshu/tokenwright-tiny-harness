import math

import numpy as np


def _g_functions(s, beta):
    """Universal functions G0..G3 of s, for beta = 2GM/r - v^2 (any sign)."""
    s = np.asarray(s, dtype=float)
    z = beta * s * s

    # Series for G3, used where the closed form would suffer cancellation.
    series = np.zeros_like(s)
    zc = np.clip(z, -1.0, 1.0)
    for k in range(9, -1, -1):
        series = series * (-zc) + 1.0 / math.factorial(2 * k + 3)
    g3 = s**3 * series

    if beta == 0.0:
        return np.ones_like(s), s, 0.5 * s * s, g3

    w = math.sqrt(abs(beta))
    x = w * s
    if beta > 0.0:
        g0, g1, half = np.cos(x), np.sin(x) / w, np.sin(0.5 * x) / w
    else:
        g0, g1, half = np.cosh(x), np.sinh(x) / w, np.sinh(0.5 * x) / w
    g2 = 2.0 * half * half
    big = np.abs(z) >= 1.0
    g3 = np.where(big, (s - g1) / beta, g3)
    return g0, g1, g2, g3


def _solve_kepler(tau, rp, GM, beta, e):
    """Solve rp*G1(s) + GM*G3(s) = tau, where tau is time since periapsis."""
    sign = np.where(tau < 0.0, -1.0, 1.0)
    target = np.abs(tau)

    # Start from an upper bound. The function is increasing and convex on the
    # range used, so Newton's method descends monotonically to the root.
    if beta > 0.0:
        s = np.minimum(np.cbrt(math.pi**2 * target / GM),
                       math.pi / math.sqrt(beta))
    else:
        s = np.cbrt(6.0 * target / GM)
        if beta < 0.0:
            w = math.sqrt(-beta)
            mean = target * w**3 / GM
            bound = np.maximum(2.2, np.arcsinh(2.0 * mean / max(e, 1.0)))
            s = np.minimum(s, bound / w)
    if rp > 0.0:
        with np.errstate(over="ignore"):
            s = np.minimum(s, target / rp)

    upper = s
    tiny = np.finfo(float).tiny
    for _ in range(80):
        g0, g1, g2, g3 = _g_functions(s, beta)
        r = np.maximum(rp * g0 + GM * g2, tiny)
        new = np.clip(s - (rp * g1 + GM * g3 - target) / r, 0.0, upper)
        done = np.all(np.abs(new - s) <= 4e-16 * np.abs(s))
        s = new
        if done:
            break
    return sign * s


def simulate(
    r0: tuple[float, float],
    v0: tuple[float, float],
    GM: float,
    t_end: float,
    dt: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive.

    pos and vel have shape (len(t), 2). If t_end is not a multiple of dt, the
    last sample is the last multiple of dt before t_end.
    The motion is evaluated analytically, so errors do not build up per step.
    """
    x0, y0 = (float(c) for c in r0)
    vx0, vy0 = (float(c) for c in v0)
    GM, t_end, dt = float(GM), float(t_end), float(dt)

    if not all(math.isfinite(c) for c in (x0, y0, vx0, vy0, GM, t_end, dt)):
        raise ValueError("all inputs must be finite")
    if GM <= 0.0:
        raise ValueError("GM must be positive")
    if dt <= 0.0:
        raise ValueError("dt must be positive")
    if t_end < 0.0:
        raise ValueError("t_end must be non-negative")
    dist = math.hypot(x0, y0)
    if dist == 0.0:
        raise ValueError("r0 must not be at the star")

    # Small tolerance so that e.g. t_end=1, dt=0.1 includes the endpoint.
    ratio = t_end / dt
    n = math.floor(ratio + 1e-9 * max(1.0, min(ratio, 1e6)))
    t = np.arange(n + 1) * dt

    # Conserved quantities and orbit shape.
    v2 = vx0 * vx0 + vy0 * vy0
    eta = x0 * vx0 + y0 * vy0
    h = x0 * vy0 - y0 * vx0
    beta = 2.0 * GM / dist - v2  # > 0 bound, 0 parabolic, < 0 hyperbolic
    c = v2 / GM - 1.0 / dist
    ex = c * x0 - eta * vx0 / GM
    ey = c * y0 - eta * vy0 / GM
    e = math.hypot(ex, ey)
    if e > 0.0:
        px, py = ex / e, ey / e  # unit vector towards periapsis
    else:
        px, py = x0 / dist, y0 / dist
    qx, qy = -py, px
    rp = h * h / (GM * (1.0 + e))

    # Universal anomaly of the starting point, measured from periapsis.
    if beta > 0.0:
        w = math.sqrt(beta)
        if e < 0.5:
            sin_e = (x0 * qx + y0 * qy) * w / h
            cos_e = (x0 * px + y0 * py) * beta / GM + e
            s0 = math.atan2(sin_e, cos_e) / w
        else:
            s0 = math.atan2(w * eta / GM, 1.0 - dist * beta / GM) / w
    elif beta < 0.0:
        w = math.sqrt(-beta)
        s0 = math.asinh(w * eta / (GM * e)) / w
    else:
        s0 = eta / GM
    _, g1, _, g3 = _g_functions(s0, beta)
    tau = t + float(rp * g1 + GM * g3)

    # Bound orbits repeat exactly: reduce to within half a period of periapsis.
    if beta > 0.0:
        period = 2.0 * math.pi * GM / (beta * math.sqrt(beta))
        tau = tau - period * np.round(tau / period)

    s = _solve_kepler(tau, rp, GM, beta, e)
    g0, g1, g2, _ = _g_functions(s, beta)
    r = np.maximum(rp * g0 + GM * g2, np.finfo(float).tiny)

    # State in the periapsis frame, then rotated into the original frame.
    a, b = rp - GM * g2, h * g1
    va, vb = -GM * g1 / r, h * g0 / r
    pos = np.column_stack((a * px + b * qx, a * py + b * qy))
    vel = np.column_stack((va * px + vb * qx, va * py + vb * qy))

    pos[0] = (x0, y0)
    vel[0] = (vx0, vy0)
    return t, pos, vel
