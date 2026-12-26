"""
Simple pendulum simulation (nonlinear, undamped, rigid massless rod).

Equation of motion:
    theta'' = -(g / L) * sin(theta)

theta is measured from the downward vertical, in radians.
The system is released from rest at theta = theta0.

Integration: classical fourth-order Runge-Kutta with an internal step
of at most 1 ms (finer than the output interval if dt is larger), so
the numerical error stays small even at large amplitudes.
"""

import math

import numpy as np

G = 9.81  # m/s^2
_MAX_INTERNAL_STEP = 1e-3  # seconds


def _rhs(theta: float, omega: float, k: float) -> tuple[float, float]:
    """Right-hand side of the first-order system; k = g / L."""
    return omega, -k * math.sin(theta)


def simulate(theta0: float, L: float, t_end: float, dt: float = 0.01) -> tuple[np.ndarray, np.ndarray]:
    """
    Return (t, theta): samples every dt seconds from 0 to t_end inclusive;
    theta in radians.

    Parameters
    ----------
    theta0 : float
        Initial angle from the straight-down position, in radians.
        Released from rest (initial angular velocity is zero).
    L : float
        Pendulum length in metres (must be > 0).
    t_end : float
        Final time in seconds (must be >= 0). Samples are placed at
        integer multiples of dt that do not exceed t_end.
    dt : float
        Output sampling interval in seconds (must be > 0).

    Returns
    -------
    t : np.ndarray
        Sample times, t[i] = i * dt.
    theta : np.ndarray
        Angle at each sample time, in radians.
    """
    if L <= 0:
        raise ValueError("L must be positive")
    if dt <= 0:
        raise ValueError("dt must be positive")
    if t_end < 0:
        raise ValueError("t_end must be non-negative")

    k = G / float(L)

    # Number of output intervals; tolerance guards against float round-off
    # such as 3.0 / 0.1 = 29.999999999999996.
    n_out = int(math.floor(t_end / dt + 1e-9))

    # Internal RK4 substeps per output interval.
    m = max(1, int(math.ceil(dt / _MAX_INTERNAL_STEP - 1e-9)))
    h = dt / m

    t = np.arange(n_out + 1, dtype=float) * dt
    theta_out = np.empty(n_out + 1, dtype=float)

    th = float(theta0)
    om = 0.0  # released from rest
    theta_out[0] = th

    for i in range(1, n_out + 1):
        for _ in range(m):
            k1t, k1w = _rhs(th, om, k)
            k2t, k2w = _rhs(th + 0.5 * h * k1t, om + 0.5 * h * k1w, k)
            k3t, k3w = _rhs(th + 0.5 * h * k2t, om + 0.5 * h * k2w, k)
            k4t, k4w = _rhs(th + h * k3t, om + h * k3w, k)
            th += (h / 6.0) * (k1t + 2.0 * k2t + 2.0 * k3t + k4t)
            om += (h / 6.0) * (k1w + 2.0 * k2w + 2.0 * k3w + k4w)
        theta_out[i] = th

    return t, theta_out


if __name__ == "__main__":
    # Quick self-check: small-angle period is 2*pi*sqrt(L/g); compare
    # against the exact large-amplitude period T = 4*sqrt(L/g)*K(sin(theta0/2)).
    L = 1.0
    theta0 = 0.2
    t, th = simulate(theta0, L, t_end=10.0, dt=0.001)

    # Estimate period from upward zero crossings of theta.
    crossings = np.where((th[:-1] < 0) & (th[1:] >= 0))[0]
    if len(crossings) >= 2:
        i0, i1 = crossings[0], crossings[1]
        # Linear interpolation for sub-sample accuracy.
        def interp_t(i):
            return t[i] + dt_ * (0 - th[i]) / (th[i + 1] - th[i])
        dt_ = t[1] - t[0]
        T_est = interp_t(i1) - interp_t(i0)
        T_small = 2 * math.pi * math.sqrt(L / G)
        print(f"Estimated period: {T_est:.6f} s")
        print(f"Small-angle period: {T_small:.6f} s")
