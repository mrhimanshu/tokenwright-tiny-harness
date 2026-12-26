"""Exact simulation of an ideal (frictionless, rigid-rod) simple pendulum.

Equation of motion:  theta'' = -(g/L) * sin(theta),  theta(0)=theta0, theta'(0)=0

Closed-form solution, valid at any amplitude:
    tan(theta/2) = tan(theta0/2) * cn(sqrt(g/L) * t, k),   k = sin(|theta0|/2)
where cn is a Jacobi elliptic function, evaluated here with the
arithmetic-geometric mean (AGM).
"""
import math

import numpy as np

G = 9.81  # m/s^2


def simulate(theta0: float, L: float, t_end: float, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """Return (t, theta): samples every dt seconds from 0 to t_end inclusive; theta in radians.

    If t_end is not a whole multiple of dt, the last sample is the final
    multiple of dt before t_end, so the spacing is always uniform.
    """
    if not all(math.isfinite(x) for x in (theta0, L, t_end, dt)):
        raise ValueError("all arguments must be finite")
    if L <= 0:
        raise ValueError("L must be positive")
    if dt <= 0:
        raise ValueError("dt must be positive")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")

    # Tolerate floating-point error in t_end/dt so the endpoint isn't lost.
    ratio = t_end / dt
    nearest = round(ratio)
    if abs(ratio - nearest) <= 1e-9 * max(1.0, ratio):
        n_steps = nearest
        t = np.arange(n_steps + 1) * dt
        if n_steps > 0:
            t[-1] = t_end
    else:
        n_steps = math.floor(ratio)
        t = np.arange(n_steps + 1) * dt

    # Measure the angle from the nearest straight-down position.
    start = math.remainder(theta0, 2.0 * math.pi)
    offset = theta0 - start

    # Balanced exactly upright (to float precision), or hanging at rest.
    if start == 0.0 or math.pi - abs(start) <= 1e-15 * max(1.0, abs(theta0)):
        return t, np.full(t.shape, float(theta0))

    k = math.sin(abs(start) / 2.0)
    k_comp = math.cos(start / 2.0)

    # AGM sequence; stores c_n / a_n for n = 1..N.
    a, b = 1.0, k_comp
    ratios = []
    for _ in range(60):
        a_next = 0.5 * (a + b)
        c_next = 0.5 * (a - b)
        b = math.sqrt(a * b)
        a = a_next
        ratios.append(c_next / a_next)
        if abs(c_next) <= 1e-15 * a_next:
            break

    # Exact period: T = 2*pi / (sqrt(g/L) * AGM(1, cos(theta0/2)))
    omega0 = math.sqrt(G / L)
    period = 2.0 * math.pi / (omega0 * a)

    # Reduce to one period, then evaluate the Jacobi amplitude phi.
    tau = np.remainder(t, period)
    phi = (2.0 ** len(ratios)) * a * omega0 * tau
    for r in reversed(ratios):
        phi = 0.5 * (phi + np.arcsin(np.clip(r * np.sin(phi), -1.0, 1.0)))

    # tan(theta/2) = tan(theta0/2) * cn, written to stay accurate near pi.
    signed_k = math.copysign(k, start)
    theta = offset + 2.0 * np.arctan2(signed_k * np.cos(phi), k_comp)
    theta[0] = theta0
    return t, theta
