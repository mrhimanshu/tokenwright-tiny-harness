"""Exact simulation of an ideal (frictionless, rigid-rod) pendulum.

theta'' = -(g / L) * sin(theta),  theta(0) = theta0,  theta'(0) = 0

Closed-form solution using Jacobi elliptic functions:
    theta(t) = 2 * atan(k * cn(w0 * t, k) / k')
with k = sin(theta0 / 2), k' = cos(theta0 / 2), w0 = sqrt(g / L).
"""

import math

import numpy as np

G = 9.81  # m/s^2


def simulate(theta0: float, L: float, t_end: float,
             dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive.

    theta is in radians, measured from straight down. If t_end is not a whole
    multiple of dt, the last sample is the last multiple of dt before t_end.
    """
    if not all(math.isfinite(x) for x in (theta0, L, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if L <= 0:
        raise ValueError("L must be positive")
    if dt <= 0:
        raise ValueError("dt must be positive")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")

    # The small tolerance prevents round-off from dropping the final sample.
    n = int(math.floor(t_end / dt + 1e-9))
    t = np.arange(n + 1, dtype=float) * dt

    # Angles outside [-pi, pi] describe the same physical position.
    # Solve for the wrapped angle, then restore the offset.
    wrapped = theta0
    if abs(theta0) > math.pi:
        wrapped = math.remainder(theta0, 2.0 * math.pi)
    offset = theta0 - wrapped

    # Equilibria: hanging straight down, or balanced exactly upright.
    if wrapped == 0.0 or abs(abs(wrapped) - math.pi) < 1e-15:
        return t, np.full_like(t, theta0)

    k = math.sin(wrapped / 2.0)
    kp = math.cos(wrapped / 2.0)
    w0 = math.sqrt(G / L)

    cn = _cn(w0 * t, kp)
    theta = 2.0 * np.arctan2(k * cn, kp) + offset
    return t, theta


def _cn(u: np.ndarray, kp: float) -> np.ndarray:
    """Jacobi elliptic cn(u) for u >= 0, given the complementary modulus kp.

    Uses the arithmetic-geometric mean (Landen transformation) method.
    Taking kp directly keeps precision for amplitudes close to pi.
    """
    a, b = 1.0, kp
    history = []
    for _ in range(40):
        history.append((a, b))
        mean = 0.5 * (a + b)
        if abs(a - b) <= 1e-9 * a:
            break
        a, b = mean, math.sqrt(a * b)

    # Use the symmetries of cn to reduce the argument to [0, K].
    quarter = math.pi / (2.0 * mean)
    v = np.mod(u, 4.0 * quarter)
    v = np.where(v > 2.0 * quarter, 4.0 * quarter - v, v)
    sign = np.where(v > quarter, -1.0, 1.0)
    v = np.where(v > quarter, 2.0 * quarter - v, v)

    phase = mean * v
    result = np.ones_like(v)  # cn(0) = 1

    nonzero = phase > 1e-12
    ratio = np.cos(phase[nonzero]) / np.sin(phase[nonzero])
    c = mean * ratio
    dn = np.ones_like(c)
    for em, en in reversed(history):
        ratio = ratio * c
        c = c * dn
        dn = (en + ratio) / (em + ratio)
        ratio = c / em

    # Here c = cn/sn and sn >= 0.
    result[nonzero] = c / np.hypot(c, 1.0)
    return sign * result
