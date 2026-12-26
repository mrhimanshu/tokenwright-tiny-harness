"""
Two-body (star fixed at origin) planetary orbit in 2D, computed analytically.

Method: universal-variable Kepler propagation (Lagrange f and g functions).
Each sample is obtained directly from the initial state at epoch, so there is
no accumulated numerical integration error: the orbit does not drift in energy
or phase no matter how long the simulation runs.

For bound (elliptic) orbits the time is reduced modulo the orbital period,
which keeps the universal-variable solve well conditioned for long durations.
"""
import math
import numpy as np


def _stumpff(z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Stumpff functions C(z), S(z), vectorized and valid for all real z."""
    z = np.asarray(z, dtype=float)
    C = np.empty_like(z)
    S = np.empty_like(z)

    small = np.abs(z) < 0.5
    if np.any(small):
        zs = z[small]
        c = np.zeros_like(zs)
        s = np.zeros_like(zs)
        p = np.ones_like(zs)  # (-z)^k
        for k in range(30):
            c += p / float(math.factorial(2 * k + 2))
            s += p / float(math.factorial(2 * k + 3))
            p *= -zs
        C[small] = c
        S[small] = s

    large = ~small
    if np.any(large):
        zl = z[large]
        sq = np.sqrt(np.abs(zl))
        sq = np.minimum(sq, 300.0)  # guard against overflow
        pos = zl > 0
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            C_l = np.where(pos,
                           (1.0 - np.cos(sq)) / zl,
                           (np.cosh(sq) - 1.0) / (-zl))
            S_l = np.where(pos,
                           (sq - np.sin(sq)) / sq**3,
                           (np.sinh(sq) - sq) / sq**3)
        C[large] = C_l
        S[large] = S_l
    return C, S


def simulate(r0: tuple[float, float], v0: tuple[float, float], GM: float,
             t_end: float, dt: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive; pos and vel have shape (len(t), 2).
    dt is the output sampling interval; use any internal method you like."""
    mu = float(GM)
    r0v = np.asarray(r0, dtype=float)
    v0v = np.asarray(v0, dtype=float)

    R0 = float(np.linalg.norm(r0v))
    v2 = float(np.dot(v0v, v0v))
    rdv = float(np.dot(r0v, v0v))
    sqmu = math.sqrt(mu)

    alpha = 2.0 / R0 - v2 / mu          # 1/a (negative for hyperbolic)
    A = rdv / sqmu
    B = 1.0 - alpha * R0

    n = int(math.floor(t_end / dt + 1e-9)) + 1
    t = np.arange(n, dtype=float) * dt

    bound = alpha > 0.0
    if bound:
        a = 1.0 / alpha
        period = 2.0 * math.pi * math.sqrt(a**3 / mu)
        tt = np.mod(t, period)           # exact periodicity for bound orbits
    else:
        a = None
        tt = t.copy()

    target = sqmu * tt                   # sqrt(mu) * t

    def Phi(chi):
        z = alpha * chi * chi
        C, S = _stumpff(z)
        return A * chi * chi * C + B * chi**3 * S + R0 * chi

    def dPhi(chi):  # equals orbital radius r(chi)
        z = alpha * chi * chi
        C, S = _stumpff(z)
        return chi * chi * C + A * chi * (1.0 - z * S) + R0 * (1.0 - z * C)

    # Bracket the root: Phi is strictly increasing in chi (dPhi = r > 0).
    guess = target / R0
    lo = np.zeros(n)
    hi0 = 2.0 * math.pi * math.sqrt(a) if bound else 1.0
    hi = np.maximum(np.maximum(guess * 2.0, hi0), 1.0)
    for _ in range(300):
        bad = Phi(hi) < target
        if not np.any(bad):
            break
        hi = np.where(bad, hi * 2.0, hi)

    # Safeguarded Newton (falls back to bisection if Newton leaves the bracket).
    chi = np.clip(guess, lo, hi)
    for _ in range(300):
        F = Phi(chi) - target
        dF = dPhi(chi)
        below = F < 0.0
        lo = np.where(below, chi, lo)
        hi = np.where(below, hi, chi)
        with np.errstate(divide="ignore", invalid="ignore"):
            newton = chi - F / dF
        ok = (newton > lo) & (newton < hi) & np.isfinite(newton)
        new = np.where(ok, newton, 0.5 * (lo + hi))
        converged = np.max(np.abs(new - chi)) <= 1e-14 * max(1.0, float(np.max(np.abs(chi))))
        chi = new
        if converged:
            break

    # Lagrange f, g functions and their derivatives.
    z = alpha * chi * chi
    C, S = _stumpff(z)
    chi2 = chi * chi
    f = 1.0 - chi2 / R0 * C
    g = tt - chi2 * chi * S / sqmu
    pos_mag = chi2 * C + A * chi * (1.0 - z * S) + R0 * (1.0 - z * C)  # r(t)
    fdot = sqmu / (pos_mag * R0) * chi * (z * S - 1.0)
    gdot = 1.0 - chi2 / pos_mag * C

    pos = f[:, None] * r0v[None, :] + g[:, None] * v0v[None, :]
    vel = fdot[:, None] * r0v[None, :] + gdot[:, None] * v0v[None, :]

    return t, pos, vel
