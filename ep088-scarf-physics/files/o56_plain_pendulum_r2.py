"""Exact simulation of an ideal, frictionless rigid-rod pendulum."""
import math

import numpy as np

G = 9.81  # m/s^2


def _sample_times(t_end: float, dt: float) -> np.ndarray:
    ratio = t_end / dt
    nearest = round(ratio)
    if math.isclose(ratio, nearest, rel_tol=1e-9, abs_tol=1e-9):
        t = np.arange(nearest + 1) * dt
        t[-1] = t_end  # remove floating-point rounding at the endpoint
        return t
    # t_end is not a multiple of dt: stop at the last full sample before it
    return np.arange(math.floor(ratio) + 1) * dt


def simulate(theta0: float, L: float, t_end: float, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive; theta in radians.

    Solves theta'' = -(G/L) sin(theta), theta(0) = theta0, theta'(0) = 0, using
        tan(theta/2) = tan(theta0/2) * cn(w0*t, k),
        k = sin(theta0/2), w0 = sqrt(G/L),
    where cn is a Jacobi elliptic function, evaluated by the
    arithmetic-geometric mean (AGM) method.

    If t_end is not a multiple of dt, the last sample is the final
    multiple of dt before t_end.
    """
    if not all(math.isfinite(x) for x in (theta0, L, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if L <= 0:
        raise ValueError("L must be positive")
    if dt <= 0:
        raise ValueError("dt must be positive")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")

    t = _sample_times(t_end, dt)

    # Reduce to [-pi, pi]; whole turns are added back at the end.
    r = math.remainder(theta0, 2.0 * math.pi)

    # Released exactly at the bottom or top: equilibrium, so no motion.
    if r == 0.0 or abs(r) == math.pi:
        return t, np.full(t.shape, float(theta0))

    k = math.sin(r / 2.0)   # signed; cn depends only on k^2
    kc = math.cos(r / 2.0)  # complementary modulus

    # AGM iteration (converges quadratically)
    a, b = 1.0, kc
    ratios = []
    while True:
        a, b, c = (a + b) / 2.0, math.sqrt(a * b), (a - b) / 2.0
        ratios.append(c / a)
        if c <= 1e-9 * a:
            break

    # The period is 2*pi / (w0 * a). Reduce the phase to a single cycle.
    w0 = math.sqrt(G / L)
    phase = np.remainder(w0 * a * t, 2.0 * math.pi)

    # Descending Landen recurrence for the Jacobi amplitude phi
    phi = phase * 2.0 ** len(ratios)
    for q in reversed(ratios):
        phi = 0.5 * (phi + np.arcsin(q * np.sin(phi)))

    theta = 2.0 * np.arctan2(k * np.cos(phi), kc) + (theta0 - r)
    theta[0] = theta0
    return t, theta
