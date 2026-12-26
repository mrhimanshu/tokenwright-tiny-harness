"""Ideal (frictionless) pendulum: point mass on a light rigid rod.

Solves theta'' = -(g/L) sin(theta), theta(0) = theta0, theta'(0) = 0
using the exact solution

    tan(theta/2) = tan(theta0/2) * cn(w*t, k),
    w = sqrt(g/L),  k = |sin(theta0/2)|

where cn is a Jacobi elliptic function, evaluated by the
arithmetic-geometric mean (AGM) method.
"""
import math

import numpy as np

G = 9.81  # m/s^2


def _jacobi_cn(u: np.ndarray, k: float, kc: float) -> np.ndarray:
    """Jacobi cn(u, k), with modulus k and complementary modulus kc > 0."""
    a, b, c = 1.0, kc, k
    ratios = []
    while abs(c) > 1e-16 * a and len(ratios) < 40:
        a, b, c = 0.5 * (a + b), math.sqrt(a * b), 0.5 * (a - b)
        ratios.append(c / a)

    phi = (2.0 ** len(ratios)) * a * u
    for r in reversed(ratios):
        phi = 0.5 * (phi + np.arcsin(np.clip(r * np.sin(phi), -1.0, 1.0)))
    return np.cos(phi)


def simulate(theta0: float, L: float, t_end: float, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive; theta in radians.

    If t_end is not a whole multiple of dt, the last sample is the final
    multiple of dt before t_end, so the spacing stays uniform.
    """
    if not all(math.isfinite(x) for x in (theta0, L, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if L <= 0:
        raise ValueError("L must be positive")
    if dt <= 0:
        raise ValueError("dt must be positive")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")

    # Sample times; tolerate floating-point error in t_end / dt.
    steps = t_end / dt
    n = round(steps)
    if abs(steps - n) <= 1e-9 * max(1.0, steps):
        t = np.arange(n + 1) * dt
        if n > 0:
            t[-1] = t_end
    else:
        t = np.arange(math.floor(steps) + 1) * dt

    # Reduce the angle to [-pi, pi]; restore any whole turns afterwards.
    start = math.remainder(theta0, 2.0 * math.pi)
    offset = theta0 - start

    # Equilibria: hanging straight down, or balanced exactly upright.
    if start == 0.0 or abs(start) == math.pi:
        return t, np.full(t.shape, float(theta0))

    k = abs(math.sin(0.5 * start))
    kc = math.cos(0.5 * start)
    cn = _jacobi_cn(math.sqrt(G / L) * t, k, kc)
    theta = offset + 2.0 * np.arctan(math.tan(0.5 * start) * cn)
    theta[0] = theta0
    return t, theta
