"""Ideal pendulum (point mass, light rigid rod, no damping), released from rest.

Uses the exact solution of  theta'' = -(g/L) sin(theta):

    k = sin(theta0/2),  w = sqrt(g/L),  K = complete elliptic integral K(k)
    theta(t) = 2 asin( k * sn(K - w t, k) )

The exact period is T = 4 K / w. The elliptic functions are evaluated with the
arithmetic-geometric mean (Abramowitz & Stegun, 16.4 and 17.6).
"""

import math

import numpy as np

G = 9.81  # m/s^2


def simulate(theta0: float, L: float, t_end: float,
             dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive; theta in radians.

    If t_end is not a whole multiple of dt, the last sample is the last
    multiple of dt that does not exceed t_end.
    """
    if not all(math.isfinite(x) for x in (theta0, L, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if L <= 0 or dt <= 0 or t_end < 0:
        raise ValueError("require L > 0, dt > 0 and t_end >= 0")

    # The small tolerance keeps the endpoint despite floating-point round-off.
    ratio = t_end / dt
    n_steps = math.floor(ratio + 1e-9 * max(1.0, ratio))
    t = np.arange(n_steps + 1, dtype=float) * dt

    # Reduce the initial angle to [-pi, pi]; whole turns are added back at the end.
    start = math.remainder(theta0, 2.0 * math.pi)
    offset = theta0 - start

    k = math.sin(start / 2.0)         # signed modulus
    k_comp = math.cos(start / 2.0)    # complementary modulus, sqrt(1 - k^2)

    # Equilibria: hanging straight down, or balanced exactly upright.
    if k == 0.0 or k_comp < 1e-12:
        return t, np.full_like(t, theta0)

    # Arithmetic-geometric mean sequence.
    a, b = 1.0, k_comp
    ratios = []  # c_n / a_n
    for _ in range(40):
        a, b, c = (a + b) / 2.0, math.sqrt(a * b), (a - b) / 2.0
        ratios.append(c / a)
        if abs(c) <= 1e-15 * a:
            break

    K = math.pi / (2.0 * a)           # quarter period in units of 1/w
    u = np.mod(math.sqrt(G / L) * t, 4.0 * K)

    # Use symmetry to evaluate the functions only on [0, K].
    u = np.where(u > 2.0 * K, 4.0 * K - u, u)
    sign = np.where(u > K, -1.0, 1.0)
    u = np.where(u > K, 2.0 * K - u, u)
    x = K - u

    # Descending recursion for the Jacobi amplitude phi = am(x, k).
    phi = (2.0 ** len(ratios)) * a * x
    for r in reversed(ratios):
        phi = 0.5 * (phi + np.arcsin(np.clip(r * np.sin(phi), -1.0, 1.0)))

    sn = np.sin(phi)
    cn = np.cos(phi)
    dn = np.hypot(k_comp, k * cn)     # sqrt(1 - k^2 sn^2), stable near k = 1

    # atan2 form of 2*asin(k*sn), well conditioned near +/- pi.
    theta = offset + sign * 2.0 * np.arctan2(k * sn, dn)
    return t, theta
