"""Exact two-body (Kepler) propagation around a star fixed at the origin.

Every sample is computed analytically from the initial state using the
universal-variable formulation, so there is no step-by-step error build-up.
"""

import math

import numpy as np

_CHUNK = 100_000
_MAX_ITER = 2200  # enough for pure bisection over the whole double range


def _stumpff(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Stumpff functions C(z) and S(z)."""
    c = np.empty_like(z)
    s = np.empty_like(z)

    small = np.abs(z) < 1.0
    if small.any():
        x = -z[small]
        cs = np.zeros_like(x)
        ss = np.zeros_like(x)
        for k in range(9, -1, -1):
            cs = cs * x + 1.0 / math.factorial(2 * k + 2)
            ss = ss * x + 1.0 / math.factorial(2 * k + 3)
        c[small] = cs
        s[small] = ss

    pos = z >= 1.0
    if pos.any():
        q = np.sqrt(z[pos])
        c[pos] = 2.0 * np.sin(q / 2.0) ** 2 / z[pos]
        s[pos] = (q - np.sin(q)) / q**3

    neg = z <= -1.0
    if neg.any():
        q = np.sqrt(-z[neg])
        c[neg] = 2.0 * np.sinh(q / 2.0) ** 2 / -z[neg]
        s[neg] = (np.sinh(q) - q) / q**3

    return c, s


def _kepler(chi, target, r0, sigma, alpha):
    """Residual of the universal Kepler equation and its derivative (radius)."""
    z = alpha * chi * chi
    c, s = _stumpff(z)
    f = sigma * chi * chi * c + (1.0 - alpha * r0) * chi**3 * s + r0 * chi - target
    r = chi * chi * c + sigma * chi * (1.0 - z * s) + r0 * (1.0 - z * c)
    # Overflow only happens far beyond the root on hyperbolic orbits.
    f = np.where(np.isfinite(f), f, np.inf)
    return f, r


def _solve(target, r0, sigma, alpha):
    """Safeguarded Newton/bisection for chi >= 0 (the residual is monotonic)."""
    lo = np.zeros_like(target)
    if alpha > 0.0:
        # target is already wrapped into one period.
        hi = np.full_like(target, 2.0 * math.pi / math.sqrt(alpha))
        chi = np.clip(alpha * target, 0.0, hi)
    else:
        hi = np.maximum(target / r0, 1e-12)
        if alpha < 0.0:
            hi = np.minimum(hi, 1.0 / math.sqrt(-alpha))
        else:
            hi = np.minimum(hi, np.cbrt(6.0 * target) + 1e-12)
        grow = np.arange(target.size)
        while grow.size:
            f, _ = _kepler(hi[grow], target[grow], r0, sigma, alpha)
            grow = grow[f < 0.0]
            lo[grow] = hi[grow]
            hi[grow] *= 2.0
        chi = 0.5 * (lo + hi)

    last_step = hi - lo
    active = np.arange(target.size)
    eps = np.finfo(float).eps

    for _ in range(_MAX_ITER):
        x = chi[active]
        f, r = _kepler(x, target[active], r0, sigma, alpha)

        a = np.where(f < 0.0, x, lo[active])
        b = np.where(f > 0.0, x, hi[active])
        lo[active] = a
        hi[active] = b

        newton = x - f / r
        good = (
            np.isfinite(newton)
            & (newton >= a)
            & (newton <= b)
            & (np.abs(newton - x) <= 0.5 * last_step[active])
        )
        new = np.where(good, newton, 0.5 * (a + b))
        new = np.where(f == 0.0, x, new)

        step = np.abs(new - x)
        chi[active] = new
        last_step[active] = step
        active = active[step > 4.0 * eps * np.abs(new)]
        if not active.size:
            break

    return chi


def simulate(
    r0: tuple[float, float],
    v0: tuple[float, float],
    GM: float,
    t_end: float,
    dt: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive.

    pos and vel have shape (len(t), 2). If t_end is not a multiple of dt,
    a final sample at exactly t_end is appended.

    A perfectly radial orbit (zero angular momentum) is treated as bouncing
    off the star, which is the limit of a very thin ellipse.
    """
    p0 = np.array(r0, dtype=float)
    u0 = np.array(v0, dtype=float)
    GM, t_end, dt = float(GM), float(t_end), float(dt)

    if not (dt > 0.0 and t_end >= 0.0 and math.isfinite(t_end)):
        raise ValueError("require dt > 0 and finite t_end >= 0")
    if not (GM >= 0.0 and math.isfinite(GM)):
        raise ValueError("GM must be finite and non-negative")

    n = math.floor(t_end / dt + 1e-9)
    t = np.arange(n + 1, dtype=float) * dt
    if t_end - t[-1] > 1e-9 * dt:
        t = np.append(t, t_end)
    else:
        t[-1] = t_end

    if GM == 0.0:
        return t, p0 + t[:, None] * u0, np.tile(u0, (t.size, 1))

    radius0 = math.hypot(*p0)
    if radius0 == 0.0:
        raise ValueError("the planet cannot start at the star")

    root_mu = math.sqrt(GM)
    sigma = float(p0 @ u0) / root_mu
    alpha = 2.0 / radius0 - float(u0 @ u0) / GM  # 1 / semi-major axis
    period = 2.0 * math.pi / (root_mu * alpha**1.5) if alpha > 0.0 else math.inf

    pos = np.empty((t.size, 2))
    vel = np.empty((t.size, 2))

    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        for start in range(0, t.size, _CHUNK):
            part = slice(start, start + _CHUNK)
            tau = np.mod(t[part], period) if math.isfinite(period) else t[part]
            chi = _solve(root_mu * tau, radius0, sigma, alpha)

            z = alpha * chi * chi
            c, s = _stumpff(z)
            _, radius = _kepler(chi, root_mu * tau, radius0, sigma, alpha)
            # Avoid infinities if a sample lands exactly on a radial collision.
            radius = np.maximum(radius, 1e-12 * radius0)

            # Lagrange coefficients
            f = 1.0 - chi * chi * c / radius0
            g = tau - chi**3 * s / root_mu
            fdot = root_mu / (radius * radius0) * chi * (z * s - 1.0)
            gdot = 1.0 - chi * chi * c / radius

            pos[part] = f[:, None] * p0 + g[:, None] * u0
            vel[part] = fdot[:, None] * p0 + gdot[:, None] * u0

    pos[0] = p0
    vel[0] = u0
    return t, pos, vel
