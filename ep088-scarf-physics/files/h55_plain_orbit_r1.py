"""
Exact two-body (Kepler) propagation in 2D.

The star sits at the origin with gravitational parameter GM. The planet's
state is converted to classical orbital elements (semi-latus rectum, eccentricity,
argument of periapsis, and true anomaly at t=0). The orbit is then advanced
analytically via Kepler's equation, so the result is exact at every sample time
and does not accumulate integration error or energy drift, no matter how long
the simulation runs.

Handles elliptic, near-parabolic (by a tiny eccentricity nudge), and hyperbolic
trajectories, and clockwise or counterclockwise motion.
"""

import numpy as np

_TWO_PI = 2.0 * np.pi


def _solve_kepler_elliptic(M: np.ndarray, e: float) -> np.ndarray:
    """Solve E - e*sin(E) = M for E (0 <= e < 1), vectorized over M."""
    # Danby starting guess: robust for all eccentricities below 1.
    E = M + 0.85 * e * np.sign(np.sin(M))
    for _ in range(100):
        f = E - e * np.sin(E) - M
        E = E - f / (1.0 - e * np.cos(E))
        if np.all(np.abs(f) <= 1e-13 * (1.0 + np.abs(M))):
            break
    return E


def _solve_kepler_hyperbolic(M: np.ndarray, e: float) -> np.ndarray:
    """Solve e*sinh(H) - H = M for H (e > 1), vectorized over M."""
    H = np.arcsinh(M / e)
    for _ in range(200):
        f = e * np.sinh(H) - H - M
        H = H - f / (e * np.cosh(H) - 1.0)
        if np.all(np.abs(f) <= 1e-13 * (1.0 + np.abs(M))):
            break
    return H


def simulate(r0: tuple[float, float], v0: tuple[float, float], GM: float,
             t_end: float, dt: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (t, pos, vel): samples every dt from 0 to t_end inclusive; pos and vel have shape (len(t), 2).
    dt is the output sampling interval; use any internal method you like."""
    mu = float(GM)
    if mu <= 0.0:
        raise ValueError("GM must be positive")
    if dt <= 0.0:
        raise ValueError("dt must be positive")
    if t_end < 0.0:
        raise ValueError("t_end must be non-negative")

    x0, y0 = float(r0[0]), float(r0[1])
    vx0, vy0 = float(v0[0]), float(v0[1])

    # Output sample times: 0, dt, 2dt, ... <= t_end (with small tolerance).
    n = int(np.floor(t_end / dt + 1e-9)) + 1
    t = np.arange(n, dtype=float) * dt

    # Angular momentum (z-component). Mirror the problem so that h > 0;
    # the output y-coordinates are mirrored back at the end.
    h_signed = x0 * vy0 - y0 * vx0
    if h_signed == 0.0:
        raise ValueError("radial trajectory (zero angular momentum) is not supported")
    sgn = 1.0 if h_signed > 0.0 else -1.0
    y0m = sgn * y0
    vy0m = sgn * vy0
    h = abs(h_signed)

    r0m = np.hypot(x0, y0m)
    if r0m == 0.0:
        raise ValueError("planet cannot start at the star")

    # Eccentricity vector: e = (v x h)/mu - r/|r| (2D form).
    ex = vy0m * h / mu - x0 / r0m
    ey = -vx0 * h / mu - y0m / r0m
    e = float(np.hypot(ex, ey))

    omega = float(np.arctan2(ey, ex)) if e > 1e-12 else 0.0
    nu0 = float(np.arctan2(y0m, x0)) - omega
    p = h * h / mu  # semi-latus rectum

    # Nudge near-parabolic orbits off e = 1 to avoid singular formulas.
    if abs(e - 1.0) < 1e-9:
        e = 1.0 + 1e-9 if e >= 1.0 else 1.0 - 1e-9

    if e < 1.0:
        # ---- Elliptic ----
        a = p / (1.0 - e * e)
        n_mm = np.sqrt(mu / a**3)
        E0 = np.arctan2(np.sqrt(1.0 - e * e) * np.sin(nu0), e + np.cos(nu0))
        M0 = E0 - e * np.sin(E0)
        M = np.mod(M0 + n_mm * t, _TWO_PI)
        E = _solve_kepler_elliptic(M, e)
        nu = 2.0 * np.arctan2(np.sqrt(1.0 + e) * np.sin(E / 2.0),
                              np.sqrt(1.0 - e) * np.cos(E / 2.0))
        r = a * (1.0 - e * np.cos(E))
    else:
        # ---- Hyperbolic ----
        a = p / (e * e - 1.0)  # positive semi-major axis magnitude
        n_mm = np.sqrt(mu / a**3)
        H0 = np.arcsinh(np.sqrt(e * e - 1.0) * np.sin(nu0) / (1.0 + e * np.cos(nu0)))
        M = (e * np.sinh(H0) - H0) + n_mm * t
        H = _solve_kepler_hyperbolic(M, e)
        nu = 2.0 * np.arctan(np.sqrt((e + 1.0) / (e - 1.0)) * np.tanh(H / 2.0))
        r = a * (e * np.cosh(H) - 1.0)

    # Perifocal-frame position and velocity, then rotate by omega.
    k = np.sqrt(mu / p)
    x_p = r * np.cos(nu)
    y_p = r * np.sin(nu)
    vx_p = -k * np.sin(nu)
    vy_p = k * (e + np.cos(nu))

    c = np.cos(omega)
    sn = np.sin(omega)
    X = x_p * c - y_p * sn
    Y = x_p * sn + y_p * c
    VX = vx_p * c - vy_p * sn
    VY = vx_p * sn + vy_p * c

    # Undo the mirroring for clockwise motion.
    Y = sgn * Y
    VY = sgn * VY

    pos = np.column_stack((X, Y))
    vel = np.column_stack((VX, VY))
    return t, pos, vel
