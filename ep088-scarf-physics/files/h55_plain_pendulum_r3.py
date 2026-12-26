import math

import numpy as np

_G = 9.81  # m/s^2


def simulate(theta0: float, L: float, t_end: float, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive; theta in radians.
    dt is the output sampling interval; use any internal method you like.

    Model: theta'' = -(g/L) sin(theta), released from rest at theta0.
    This is the full nonlinear equation (no small-angle approximation), integrated
    with classical RK4 using internal steps of at most ~1 ms. Output samples land
    exactly on the grid t = k*dt for k = 0..floor(t_end/dt).
    """
    if not (L > 0.0):
        raise ValueError("L must be positive")
    if not (dt > 0.0):
        raise ValueError("dt must be positive")
    if t_end < 0.0:
        raise ValueError("t_end must be non-negative")

    w2 = _G / L  # (g/L), so theta'' = -w2 * sin(theta)

    n_out = int(math.floor(t_end / dt + 1e-9))
    t = np.arange(n_out + 1, dtype=float) * dt

    # Internal integration: at most ~1 ms per RK4 step, subdividing each output interval.
    h_max = 1e-3
    n_sub = max(1, int(math.ceil(dt / h_max * (1.0 - 1e-9))))
    h = dt / n_sub
    half_h = 0.5 * h
    sin = math.sin

    theta = np.empty(n_out + 1, dtype=float)
    theta[0] = float(theta0)

    th = float(theta0)  # angle (rad)
    om = 0.0            # angular velocity (rad/s), released from rest

    for i in range(1, n_out + 1):
        for _ in range(n_sub):
            # RK4 for the system: th' = om, om' = -w2*sin(th)
            a1 = om
            b1 = -w2 * sin(th)

            a2 = om + half_h * b1
            b2 = -w2 * sin(th + half_h * a1)

            a3 = om + half_h * b2
            b3 = -w2 * sin(th + half_h * a2)

            a4 = om + h * b3
            b4 = -w2 * sin(th + h * a3)

            th += (h / 6.0) * (a1 + 2.0 * a2 + 2.0 * a3 + a4)
            om += (h / 6.0) * (b1 + 2.0 * b2 + 2.0 * b3 + b4)
        theta[i] = th

    return t, theta
