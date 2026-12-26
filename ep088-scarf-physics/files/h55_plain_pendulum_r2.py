"""
Simple pendulum simulation: point mass on a light rigid rod, no friction or drag.

Equation of motion (exact, nonlinear):
    theta'' = -(g / L) * sin(theta)

Integrated with classical fourth-order Runge-Kutta using a fixed internal step
that is much smaller than the output interval and much smaller than the
small-angle period, so the output is accurate for any amplitude.
"""

import math

import numpy as np

G = 9.81  # m/s^2


def simulate(theta0: float, L: float, t_end: float, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive; theta in radians.
    dt is the output sampling interval; use any internal method you like."""
    theta0 = float(theta0)
    L = float(L)
    t_end = float(t_end)
    dt = float(dt)

    if L <= 0.0:
        raise ValueError("L must be positive")
    if dt <= 0.0:
        raise ValueError("dt must be positive")
    if t_end < 0.0:
        raise ValueError("t_end must be non-negative")

    k = G / L  # omega_0^2

    # Internal step: at most ~1/4000 of the small-angle period, and an integer
    # number of substeps per output interval so output times land exactly.
    small_angle_period = 2.0 * math.pi * math.sqrt(L / G)
    h_target = small_angle_period / 4000.0
    n_sub = max(1, math.ceil(dt / h_target - 1e-12))
    h = dt / n_sub
    half_h = 0.5 * h
    h_sixth = h / 6.0

    # Number of output samples: 0, dt, 2dt, ..., up to and including t_end.
    n_out = int(math.floor(t_end / dt + 1e-9)) + 1
    t = np.arange(n_out, dtype=float) * dt
    theta = np.empty(n_out, dtype=float)
    theta[0] = theta0

    th = theta0
    w = 0.0  # released from rest

    for i in range(1, n_out):
        for _ in range(n_sub):
            # RK4 for the first-order system (th, w)' = (w, -k sin th)
            k1t = w
            k1w = -k * math.sin(th)

            k2t = w + half_h * k1w
            k2w = -k * math.sin(th + half_h * k1t)

            k3t = w + half_h * k2w
            k3w = -k * math.sin(th + half_h * k2t)

            k4t = w + h * k3w
            k4w = -k * math.sin(th + h * k3t)

            th += h_sixth * (k1t + 2.0 * k2t + 2.0 * k3t + k4t)
            w += h_sixth * (k1w + 2.0 * k2w + 2.0 * k3w + k4w)

        theta[i] = th

    return t, theta


def exact_period(theta0: float, L: float) -> float:
    """Exact period of a pendulum released from rest at theta0 (for checking the demo):
        T = 4 * sqrt(L/g) * K(m),  m = sin^2(theta0/2),
    where K is the complete elliptic integral of the first kind (computed via AGM)."""
    m = math.sin(0.5 * abs(float(theta0))) ** 2
    a, b = 1.0, math.sqrt(1.0 - m)
    for _ in range(64):
        a, b = 0.5 * (a + b), math.sqrt(a * b)
        if abs(a - b) < 1e-15 * a:
            break
    K = math.pi / (2.0 * a)
    return 4.0 * math.sqrt(L / G) * K
