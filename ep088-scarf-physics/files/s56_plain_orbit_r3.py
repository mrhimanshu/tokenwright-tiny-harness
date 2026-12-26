"""Exact two-body (Kepler) propagation in 2D using universal variables.

Every sample is computed directly from the initial state, so integration
error does not accumulate. Bound orbits are wrapped by their period.

Notes:
* If t_end is not a multiple of dt, t_end is appended as a final sample.
* Purely radial orbits (zero angular momentum) are continued through the
  collision as a "bounce". The speed at the exact collision is unbounded,
  so it is returned as a finite but meaningless or very large value.
"""

import math

import numpy as np


def _stumpff(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the Stumpff functions C(z) and S(z)."""
    c = np.empty_like(z)
    s = np.empty_like(z)

    # Series near zero avoids catastrophic cancellation.
    small = np.abs(z) < 1.0
    x = -z[small]
    cs = np.zeros_like(x)
    ss = np.zeros_like(x)
    for k in range(10, -1, -1):
        cs = cs * x + 1.0 / math.factorial(2 * k + 2)
        ss = ss * x + 1.0 / math.factorial(2 * k + 3)
    c[small] = cs
    s[small] = ss

    pos = z >= 1.0
    q = np.sqrt(z[pos])
    c[pos] = 2.0 * np.sin(0.5 * q) ** 2 / z[pos]
    s[pos] = (q - np.sin(q)) / (q * z[pos])

    neg = z <= -1.0
    q = np.sqrt(-z[neg])
    c[neg] = 2.0 * np.sinh(0.5 * q) ** 2 / -z[neg]
    s[neg] = (np.sinh(q) - q) / (q * -z[neg])
    return c, s


def _solve_chi(tau, r0, sigma, alpha, sqrt_mu):
    """Solve the universal Kepler equation for chi, given tau >= 0.

    The equation is monotonic in chi (its derivative is the radius), so a
    bracketed Newton iteration with a bisection fallback always converges.
    """
    target = sqrt_mu * tau

    def evaluate(chi, goal):
        z = alpha * chi * chi
        c, s = _stumpff(z)
        f = (sigma * chi**2 * c + (1.0 - alpha * r0) * chi**3 * s
             + r0 * chi - goal)
        r = chi**2 * c + sigma * chi * (1.0 - z * s) + r0 * (1.0 - z * c)
        # Overflow only happens far beyond the root.
        f = np.where(np.isfinite(f), f, np.inf)
        return f, r

    lo = np.zeros_like(tau)
    if alpha > 0.0:
        # One full revolution bounds the root.
        hi = np.full_like(tau, 2.0 * math.pi / math.sqrt(alpha))
        chi = np.minimum(target * alpha, hi)
    else:
        hi = np.full_like(tau, math.sqrt(r0))
        for _ in range(1100):
            low = evaluate(hi, target)[0] < 0.0
            if not low.any():
                break
            lo[low] = hi[low]
            hi[low] *= 2.0
        chi = 0.5 * (lo + hi)

    active = np.arange(tau.size)
    previous = np.full_like(tau, np.inf)
    for _ in range(250):
        if active.size == 0:
            break
        x = chi[active]
        f, r = evaluate(x, target[active])

        lo[active] = np.where(f < 0.0, x, lo[active])
        hi[active] = np.where(f > 0.0, x, hi[active])
        a, b = lo[active], hi[active]

        new = x - f / r
        # Bisect if Newton leaves the bracket or is converging slowly.
        bad = (~np.isfinite(new) | (new < a) | (new > b)
               | (np.abs(f) > 0.5 * previous[active]))
        new = np.where(bad, 0.5 * (a + b), new)
        new = np.where(f == 0.0, x, new)

        previous[active] = np.where(bad, np.inf, np.abs(f))
        chi[active] = new
        done = np.abs(new - x) <= 4e-16 * np.abs(new)
        active = active[~done]
    return chi


def simulate(
    r0: tuple[float, float],
    v0: tuple[float, float],
    GM: float,
    t_end: float,
    dt: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel) sampled every dt from 0 to t_end inclusive."""
    p0 = np.asarray(r0, dtype=float)
    u0 = np.asarray(v0, dtype=float)
    mu = float(GM)

    if not (math.isfinite(dt) and dt > 0.0):
        raise ValueError("dt must be positive and finite")
    if not (math.isfinite(t_end) and t_end >= 0.0):
        raise ValueError("t_end must be non-negative and finite")
    if not (math.isfinite(mu) and mu >= 0.0):
        raise ValueError("GM must be non-negative and finite")

    n = int(math.floor(t_end / dt * (1.0 + 1e-12)))
    t = np.arange(n + 1, dtype=float) * dt
    if t_end - t[-1] > 1e-9 * dt:
        t = np.append(t, t_end)
    else:
        t[-1] = min(t[-1], t_end)

    if mu == 0.0:
        return t, p0 + t[:, None] * u0, np.tile(u0, (t.size, 1))

    radius0 = math.hypot(*p0)
    if radius0 == 0.0:
        raise ValueError("the planet cannot start at the star")

    sqrt_mu = math.sqrt(mu)
    sigma = float(p0 @ u0) / sqrt_mu
    alpha = 2.0 / radius0 - float(u0 @ u0) / mu  # 1 / semi-major axis

    pos = np.empty((t.size, 2))
    vel = np.empty((t.size, 2))

    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        tau = t
        if alpha > 0.0:
            period = 2.0 * math.pi / (sqrt_mu * alpha * math.sqrt(alpha))
            if math.isfinite(period) and period > 0.0:
                tau = np.fmod(t, period)

        # Work in chunks to limit temporary memory on long runs.
        chunk = 100_000
        for start in range(0, t.size, chunk):
            part = slice(start, start + chunk)
            dtau = tau[part]
            chi = _solve_chi(dtau, radius0, sigma, alpha, sqrt_mu)

            z = alpha * chi * chi
            c, s = _stumpff(z)
            r = (chi**2 * c + sigma * chi * (1.0 - z * s)
                 + radius0 * (1.0 - z * c))
            r = np.maximum(r, 1e-15 * radius0)

            # Lagrange f and g coefficients.
            f = 1.0 - chi**2 * c / radius0
            g = dtau - chi**3 * s / sqrt_mu
            fdot = sqrt_mu / radius0 * (chi * (z * s - 1.0) / r)
            gdot = 1.0 - chi**2 * c / r

            pos[part] = f[:, None] * p0 + g[:, None] * u0
            vel[part] = fdot[:, None] * p0 + gdot[:, None] * u0

    pos[0] = p0
    vel[0] = u0
    return t, pos, vel
