"""
Exact two-body Kepler propagator in 2D (star fixed at origin).

The orbit is propagated analytically using Lagrange f and g functions with
universal variables (Stumpff functions). This is exact for any elapsed time,
so there is no integration error and no secular energy or angular-momentum
drift, no matter how long the simulation runs. Each output sample is computed
directly from the initial state, so errors do not accumulate between samples.

For elliptic orbits the elapsed time is reduced modulo the orbital period
before solving, which keeps the numbers well conditioned for very long runs.
"""

import numpy as np


def _stumpff(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Stumpff functions C(z), S(z), vectorized and valid for z > 0, z < 0, z ~ 0."""
    z = np.asarray(z, dtype=float)
    C = np.empty_like(z)
    S = np.empty_like(z)

    small = np.abs(z) < 1e-4
    zs = z[small]
    C[small] = 0.5 - zs / 24.0 + zs**2 / 720.0 - zs**3 / 40320.0
    S[small] = 1.0 / 6.0 - zs / 120.0 + zs**2 / 5040.0 - zs**3 / 362880.0

    big = ~small
    zb = z[big]
    sz = np.sqrt(np.abs(zb))
    Cb = np.empty_like(zb)
    Sb = np.empty_like(zb)
    pos = zb > 0.0
    neg = ~pos
    with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
        szp = sz[pos]
        Cb[pos] = (1.0 - np.cos(szp)) / zb[pos]
        Sb[pos] = (szp - np.sin(szp)) / szp**3
        szn = sz[neg]
        Cb[neg] = (1.0 - np.cosh(szn)) / zb[neg]
        Sb[neg] = (np.sinh(szn) - szn) / szn**3
    C[big] = Cb
    S[big] = Sb
    return C, S


def simulate(r0: tuple[float, float], v0: tuple[float, float], GM: float,
             t_end: float, dt: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive; pos and vel have shape (len(t), 2).
    dt is the output sampling interval; use any internal method you like."""
    r0v = np.asarray(r0, dtype=float)
    v0v = np.asarray(v0, dtype=float)
    mu = float(GM)
    sqmu = np.sqrt(mu)

    n = int(np.floor(t_end / dt + 1e-9)) + 1
    t = np.arange(n, dtype=float) * dt

    r0n = float(np.linalg.norm(r0v))
    v0sq = float(np.dot(v0v, v0v))
    vr0 = float(np.dot(r0v, v0v))
    alpha = 2.0 / r0n - v0sq / mu          # 1/a (positive for ellipse)

    # Elliptic orbits are periodic: reduce time modulo the period.
    if alpha > 1e-12:
        period = 2.0 * np.pi / (sqmu * alpha**1.5)
        tr = np.mod(t, period)
    else:
        tr = t

    target = sqmu * tr                      # Kepler equation in universal form
    A = r0n * vr0 / sqmu
    B = 1.0 - alpha * r0n

    def evaluate(chi):
        z = alpha * chi**2
        C, S = _stumpff(z)
        F = A * chi**2 * C + B * chi**3 * S + r0n * chi
        Fp = A * chi * (1.0 - z * S) + B * chi**2 * C + r0n   # = dF/dchi = r
        return F, Fp, C, S, z

    # F(chi) is monotonically increasing (dF/dchi = r > 0), so bracketing is safe.
    lo = np.full(n, -1.0)
    hi = np.full(n, 1.0)
    for _ in range(400):
        Flo, _, _, _, _ = evaluate(lo)
        m = Flo > target
        if not m.any():
            break
        lo[m] *= 2.0
    for _ in range(400):
        Fhi, _, _, _, _ = evaluate(hi)
        m = Fhi < target
        if not m.any():
            break
        hi[m] *= 2.0

    # Safeguarded Newton iteration (falls back to bisection if a step leaves the bracket).
    chi = np.clip(target / r0n, lo, hi)
    for _ in range(200):
        F, Fp, _, _, _ = evaluate(chi)
        g = F - target
        lo = np.where(g < 0.0, chi, lo)
        hi = np.where(g > 0.0, chi, hi)
        with np.errstate(divide="ignore", invalid="ignore"):
            newton = chi - g / Fp
        bad = ~np.isfinite(newton) | (newton <= lo) | (newton >= hi)
        new_chi = np.where(bad, 0.5 * (lo + hi), newton)
        done = np.abs(new_chi - chi) <= 1e-13 * (1.0 + np.abs(chi))
        chi = new_chi
        if np.all(done):
            break

    # Lagrange f and g functions.
    _, _, C, S, z = evaluate(chi)
    f = 1.0 - chi**2 / r0n * C
    g = tr - chi**3 / sqmu * S
    pos = f[:, None] * r0v[None, :] + g[:, None] * v0v[None, :]
    rn = np.linalg.norm(pos, axis=1)
    fdot = sqmu / (rn * r0n) * chi * (z * S - 1.0)
    gdot = 1.0 - chi**2 / rn * C
    vel = fdot[:, None] * r0v[None, :] + gdot[:, None] * v0v[None, :]

    return t, pos, vel
