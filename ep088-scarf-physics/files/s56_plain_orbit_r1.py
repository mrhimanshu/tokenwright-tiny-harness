"""Exact two-body (Kepler) propagation in 2D with the star fixed at the origin.

Every sample is computed directly from the initial state, so integration error
does not accumulate and `dt` has no effect on accuracy.
"""
import math

import numpy as np


def _stumpff(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Stumpff functions C(z) and S(z)."""
    c = np.empty_like(z)
    s = np.empty_like(z)

    small = np.abs(z) < 0.5
    pos = (z >= 0.5)
    neg = (z <= -0.5)

    # Power series near zero avoids catastrophic cancellation.
    x = z[small]
    term_c = np.full_like(x, 0.5)
    term_s = np.full_like(x, 1.0 / 6.0)
    sum_c = term_c.copy()
    sum_s = term_s.copy()
    for k in range(1, 10):
        term_c = term_c * (-x / ((2 * k + 1) * (2 * k + 2)))
        term_s = term_s * (-x / ((2 * k + 2) * (2 * k + 3)))
        sum_c += term_c
        sum_s += term_s
    c[small] = sum_c
    s[small] = sum_s

    q = np.sqrt(z[pos])
    c[pos] = 2.0 * np.sin(q / 2.0) ** 2 / z[pos]
    s[pos] = (q - np.sin(q)) / q**3

    q = np.sqrt(-z[neg])
    c[neg] = 2.0 * np.sinh(q / 2.0) ** 2 / -z[neg]
    s[neg] = (np.sinh(q) - q) / q**3

    return c, s


def _kepler(chi, alpha, r0, sigma):
    """Universal Kepler function (equal to sqrt(GM)*t) and its derivative (radius)."""
    z = alpha * chi**2
    c, s = _stumpff(z)
    value = sigma * chi**2 * c + (1.0 - alpha * r0) * chi**3 * s + r0 * chi
    radius = chi**2 * c + sigma * chi * (1.0 - z * s) + r0 * (1.0 - z * c)
    return value, radius


def _solve(target, alpha, r0, sigma):
    """Solve the universal Kepler equation for chi >= 0 (safeguarded Newton)."""
    lo = np.zeros_like(target)

    if alpha > 0:
        # One full revolution bounds the reduced time.
        hi = np.full_like(target, 2.0 * math.pi / math.sqrt(alpha) * (1 + 1e-12))
        chi = np.clip(alpha * target, lo, hi)
    else:
        hi = np.full_like(target, math.sqrt(r0))
        for _ in range(2000):
            value, _r = _kepler(hi, alpha, r0, sigma)
            short = value < target  # overflow (inf/nan) counts as large enough
            if not short.any():
                break
            lo[short] = hi[short]
            hi[short] *= 2.0
        chi = 0.5 * (lo + hi)

    active = target > 0
    chi[~active] = 0.0
    eps = np.finfo(float).eps

    for iteration in range(300):
        idx = np.nonzero(active)[0]
        if idx.size == 0:
            break
        x = chi[idx]
        value, radius = _kepler(x, alpha, r0, sigma)
        error = value - target[idx]

        below = error < 0
        lo[idx[below]] = x[below]
        hi[idx[~below]] = x[~below]
        a, b = lo[idx], hi[idx]

        newton = x - error / radius
        converged = (
            (error == 0)
            | (np.abs(newton - x) <= 4 * eps * np.abs(x))
            | (b - a <= 4 * eps * b)
        )
        use_mid = ~np.isfinite(newton) | (newton <= a) | (newton >= b)
        if iteration % 5 == 4:
            use_mid[:] = True
        step = np.where(use_mid, 0.5 * (a + b), newton)

        chi[idx] = np.where(converged, x, step)
        active[idx[converged]] = False

    return chi


def simulate(
    r0: tuple[float, float],
    v0: tuple[float, float],
    GM: float,
    t_end: float,
    dt: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive.

    If t_end is not a multiple of dt, a final sample at t_end is appended.
    pos and vel have shape (len(t), 2).
    """
    p0 = np.asarray(r0, dtype=float)
    u0 = np.asarray(v0, dtype=float)
    if p0.shape != (2,) or u0.shape != (2,):
        raise ValueError("r0 and v0 must be 2D vectors")
    if not (np.isfinite(p0).all() and np.isfinite(u0).all()):
        raise ValueError("r0 and v0 must be finite")
    if not (math.isfinite(GM) and GM > 0):
        raise ValueError("GM must be positive")
    if not (math.isfinite(dt) and dt > 0):
        raise ValueError("dt must be positive")
    if not (math.isfinite(t_end) and t_end >= 0):
        raise ValueError("t_end must be non-negative")

    dist = math.hypot(*p0)
    if dist == 0:
        raise ValueError("the planet cannot start inside the star (r0 = 0)")

    ratio = t_end / dt
    n = math.floor(ratio + 1e-9)
    t = np.arange(n + 1, dtype=float) * dt
    if ratio - n > 1e-9:
        t = np.append(t, t_end)
    else:
        t[-1] = t_end

    root_mu = math.sqrt(GM)
    alpha = 2.0 / dist - float(u0 @ u0) / GM  # 1 / semi-major axis
    sigma = float(p0 @ u0) / root_mu

    tau = t
    if alpha > 0:
        period = 2.0 * math.pi / (root_mu * alpha**1.5)
        tau = np.fmod(t, period)

    pos = np.empty((t.size, 2))
    vel = np.empty((t.size, 2))

    # Work in chunks to limit temporary memory on very long runs.
    chunk = 100_000
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        for start in range(0, t.size, chunk):
            part = slice(start, start + chunk)
            chi = _solve(root_mu * tau[part], alpha, dist, sigma)

            z = alpha * chi**2
            c, s = _stumpff(z)
            _value, radius = _kepler(chi, alpha, dist, sigma)
            # Only reachable for a purely radial orbit hitting the star.
            radius = np.maximum(radius, dist * 1e-12)

            f = 1.0 - chi**2 * c / dist
            g = (dist * chi * (1.0 - z * s) + sigma * chi**2 * c) / root_mu
            f_dot = root_mu / (radius * dist) * chi * (z * s - 1.0)
            g_dot = 1.0 - chi**2 * c / radius

            pos[part] = f[:, None] * p0 + g[:, None] * u0
            vel[part] = f_dot[:, None] * p0 + g_dot[:, None] * u0

    pos[0] = p0
    vel[0] = u0
    return t, pos, vel
