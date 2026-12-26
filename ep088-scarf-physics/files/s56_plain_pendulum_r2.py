"""Frictionless rigid-rod pendulum, released from rest.

Equation of motion:  theta'' = -(g / L) * sin(theta)

Exact solution, with k = sin(theta0 / 2), m = k**2, w = sqrt(g / L):

    sin(theta(t) / 2) = k * sn(w*t + K(m), m)

sn is the Jacobi elliptic sine and K is the complete elliptic integral of the
first kind. Both are evaluated with the arithmetic-geometric mean (AGM).
The exact period is T = 4 * K(m) / w.
"""

import math

import numpy as np

G = 9.81  # m/s^2


def simulate(theta0: float, L: float, t_end: float,
             dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive.

    theta is in radians. If t_end is not a whole multiple of dt, the last
    sample is the last multiple of dt before t_end, so spacing stays uniform.
    """
    if not all(math.isfinite(x) for x in (theta0, L, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if L <= 0:
        raise ValueError("L must be positive")
    if dt <= 0:
        raise ValueError("dt must be positive")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")

    # The small tolerance stops round-off from dropping the final sample.
    n_steps = math.floor(t_end / dt + 1e-9)
    t = np.minimum(np.arange(n_steps + 1) * dt, t_end)

    # Equivalent starting angle in [-pi, pi]. The whole turns are added back
    # at the end, so that theta[0] equals theta0.
    start = math.remainder(theta0, 2 * math.pi)
    offset = theta0 - start

    # Exactly inverted: an (unstable) equilibrium, so the mass stays there.
    if math.pi - abs(start) <= 1e-15:
        return t, np.full_like(t, theta0)

    k = math.sin(start / 2)
    k_comp = math.cos(start / 2)  # sqrt(1 - k**2), accurate near inversion

    # AGM sequence
    a, b = 1.0, k_comp
    ratios = []
    while abs(a - b) > 1e-15 * a and len(ratios) < 40:
        a, b, c = (a + b) / 2, math.sqrt(a * b), (a - b) / 2
        ratios.append(c / a)

    # K = pi / (2a), hence a * (w*t + K) = a*w*t + pi/2.
    # Reducing modulo 2*pi here limits round-off at long times.
    omega0 = math.sqrt(G / L)
    phase = np.fmod(a * omega0 * t, 2 * math.pi) + math.pi / 2

    # Descending Landen recursion for the Jacobi amplitude
    phi = phase * 2.0 ** len(ratios)
    for ratio in reversed(ratios):
        phi = (phi + np.arcsin(ratio * np.sin(phi))) / 2

    sn = np.sin(phi)
    cn = np.cos(phi)

    # atan2 form of 2*asin(k*sn), which stays accurate near +/- pi
    theta = 2 * np.arctan2(k * sn, np.hypot(cn, k_comp * sn))

    return t, theta + offset
