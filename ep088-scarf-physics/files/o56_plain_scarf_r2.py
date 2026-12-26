import math

import numpy as np

ROWS, COLS = 144, 52
L = 0.01                      # grid spacing, m
TOTAL_MASS = 0.15             # kg
M = TOTAL_MASS / (ROWS * COLS)
G = 9.81

# Fabric
THREAD_K = 1.0e4              # N/m per 1 cm link (about 0.2 % strain in strong wind)
SHEAR_K, SHEAR_D = 12.0, 1.0e-3
BEND_K = 6.0e-5 / L ** 2      # bending rigidity 6e-5 N*m
BEND_D = 2.0e-4

# Air
RHO = 1.2
SKIN_FRICTION = 0.03
TURBULENCE = 0.12             # rms gusts as a fraction of the wind speed

# Self-contact
THICKNESS = 0.010
SEARCH_RADIUS = 0.016
SEARCH_EVERY = 4
FRICTION = 0.3

BASE_RATE = 1500.0            # internal steps per second

# Arrays inside the solver are laid out as (xyz, row, column).


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _solve_tridiagonal(diag, off, rhs):
    """Solve many symmetric tridiagonal systems (chain axis 0), in place."""
    d, e, b = list(diag), list(off), list(rhs)
    n = len(d)
    for i in range(1, n):
        w = e[i - 1] / d[i - 1]
        d[i] -= w * e[i - 1]
        b[i] -= w * b[i - 1]
    b[n - 1] /= d[n - 1]
    for i in range(n - 2, -1, -1):
        b[i] -= e[i] * b[i + 1]
        b[i] /= d[i]


def _project_threads(q, compliance, pinned):
    """Implicit length solve of whole threads running along axis 1 of q."""
    n = q[:, 1:] - q[:, :-1]
    length = np.sqrt(_dot(n, n))
    np.maximum(length, 1e-9, out=length)
    n /= length
    s = length - L
    diag = np.full_like(s, 2.0 + compliance)
    if pinned:
        diag[0] = 1.0 + compliance
    off = -_dot(n[:, 1:], n[:, :-1])
    _solve_tridiagonal(diag, off, s)
    n *= s
    if pinned:
        q[:, 1:-1] += n[:, 1:]
    else:
        q[:, :-1] += n
    q[:, 1:] -= n


def _add_bending(f, y):
    """Bending force; y = k * position + damping * velocity."""
    c = y[:, :-2] - 2.0 * y[:, 1:-1] + y[:, 2:]
    f[:, :-2] -= c
    f[:, 2:] -= c
    c *= 2.0
    f[:, 1:-1] += c
    c = y[:, :, :-2] - 2.0 * y[:, :, 1:-1] + y[:, :, 2:]
    f[:, :, :-2] -= c
    f[:, :, 2:] -= c
    c *= 2.0
    f[:, :, 1:-1] += c


def _diagonal_force(d, dv):
    length = np.sqrt(_dot(d, d))
    np.maximum(length, 1e-9, out=length)
    n = d / length
    n *= SHEAR_K * (length - L * math.sqrt(2.0)) + SHEAR_D * _dot(n, dv)
    return n


def _gaussian_smoother(n, sigma):
    i = np.arange(n) * L
    w = np.exp(-0.5 * ((i[:, None] - i[None, :]) / sigma) ** 2)
    return w / w.sum(axis=1, keepdims=True)


class _Gusts:
    """Divergence-free random eddies carried along by the mean wind."""

    def __init__(self, wind, modes=8, seed=7):
        rng = np.random.default_rng(seed)
        wavelength = np.geomspace(0.3, 1.8, modes)
        k = rng.normal(size=(modes, 3))
        k /= np.linalg.norm(k, axis=1, keepdims=True)
        a = np.cross(k, rng.normal(size=(modes, 3)))
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        amp = np.sqrt(wavelength)
        # Scale so that each velocity component has the requested rms on average
        amp *= TURBULENCE * abs(wind) * math.sqrt(6.0 / np.sum(amp ** 2))
        self.k = k * (2.0 * np.pi / wavelength)[:, None]
        self.a = a * amp[:, None]
        self.phase = rng.uniform(0.0, 2.0 * np.pi, modes)
        self.wind = wind

    def __call__(self, pos, t):
        arg = pos.reshape(3, -1).T @ self.k.T
        arg += self.phase - self.k[:, 0] * self.wind * t
        return (np.cos(arg) @ self.a).T.reshape(pos.shape)


_ROW_OF = np.repeat(np.arange(ROWS), COLS)
_COL_OF = np.tile(np.arange(COLS), ROWS)


def _find_pairs(p):
    """Pairs of non-adjacent points closer than SEARCH_RADIUS."""
    q = p.reshape(3, -1)
    c = np.floor((q - q.min(axis=1, keepdims=True)) / SEARCH_RADIUS)
    c = c.astype(np.int64) + 1
    ny, nz = int(c[1].max()) + 2, int(c[2].max()) + 2
    key = (c[0] * ny + c[1]) * nz + c[2]
    order = np.argsort(key)
    ks = key[order]
    idx = np.arange(ks.size)
    out_i, out_j = [], []
    for dx, dy in ((0, 0), (0, 1), (1, -1), (1, 0), (1, 1)):
        base = ks + (dx * ny + dy) * nz
        if dx == 0 and dy == 0:
            lo = idx + 1
        else:
            lo = np.searchsorted(ks, base - 1, side="left")
        hi = np.searchsorted(ks, base + 1, side="right")
        count = np.maximum(hi - lo, 0)
        total = int(count.sum())
        if total == 0:
            continue
        first = np.cumsum(count) - count
        b = np.arange(total) + np.repeat(lo - first, count)
        i, j = order[np.repeat(idx, count)], order[b]
        far = (np.abs(_ROW_OF[i] - _ROW_OF[j]) > 1) | (
            np.abs(_COL_OF[i] - _COL_OF[j]) > 1)
        out_i.append(i[far])
        out_j.append(j[far])
    if not out_i:
        return idx[:0], idx[:0]
    i, j = np.concatenate(out_i), np.concatenate(out_j)
    d = q[:, i] - q[:, j]
    near = _dot(d, d) < SEARCH_RADIUS ** 2
    return i[near], j[near]


def _collide(p, x, pairs, dt):
    """Inelastic self-contact with friction, applied to predicted positions."""
    i, j = pairs
    if i.size == 0:
        return
    q, q0 = p.reshape(3, -1), x.reshape(3, -1)
    d = q[:, i] - q[:, j]
    dist2 = _dot(d, d)
    hit = np.nonzero(dist2 < THICKNESS ** 2)[0]
    if hit.size == 0:
        return
    i, j, d = i[hit], j[hit], d[:, hit]
    dist = np.sqrt(dist2[hit])
    d0 = q0[:, i] - q0[:, j]
    # Stop the approach; ease existing overlap apart slowly so nothing pops.
    target = np.minimum(THICKNESS, np.sqrt(_dot(d0, d0)) + 0.3 * dt)
    corr = np.maximum(target - dist, 0.0)
    n = d / np.maximum(dist, 1e-9)
    slip = d - d0
    slip -= n * _dot(slip, n)
    slip_len = np.sqrt(_dot(slip, slip))
    grip = np.minimum(1.0, FRICTION * corr / np.maximum(slip_len, 1e-12))
    move = 0.5 * (corr * n - grip * slip)

    size = q.shape[1]
    count = np.bincount(i, minlength=size) + np.bincount(j, minlength=size)
    np.maximum(count, 1, out=count)
    for a in range(3):
        delta = (np.bincount(i, weights=move[a], minlength=size)
                 - np.bincount(j, weights=move[a], minlength=size)) / count
        p[a] += delta.reshape(ROWS, COLS)


def _cell_mean(a):
    s = a[:, 1:] + a[:, :-1]
    return 0.25 * (s[:, :, 1:] + s[:, :, :-1])


def simulate(duration: float = 4.0, wind_speed: float = 5.0,
             fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres,
    one frame every 1/fps s; frame 0 is the initial state."""
    wind = float(wind_speed)
    n_frames = int(duration * fps) + 1
    rate = BASE_RATE * max(1.0, abs(wind) / 12.0)
    substeps = max(1, math.ceil(rate / fps))
    dt = 1.0 / (fps * substeps)

    x = np.zeros((3, ROWS, COLS))
    x[1] = L * np.arange(COLS)[None, :]
    x[2] = -L * np.arange(ROWS)[:, None]
    top = x[:, 0].copy()
    v = np.zeros_like(x)

    frames = np.empty((n_frames, ROWS, COLS, 3))
    frames[0] = x.transpose(1, 2, 0)

    compliance = M / (THREAD_K * dt * dt)
    # Air pressure is non-local: it cannot follow centimetre-size wrinkles.
    smooth_r = _gaussian_smoother(ROWS - 1, 0.045)
    smooth_c = _gaussian_smoother(COLS - 1, 0.030).T
    gusts = _Gusts(wind)
    air = np.zeros((3, ROWS - 1, COLS - 1))
    pairs = None
    step = 0

    for frame in range(1, n_frames):
        for _ in range(substeps):
            if step % SEARCH_EVERY == 0:
                pairs = _find_pairs(x)
                if wind != 0.0:
                    air = gusts(_cell_mean(x), step * dt)
                    air[0] += wind

            f = np.zeros_like(x)
            f[2] = -M * G
            _add_bending(f, BEND_K * x + BEND_D * v)

            # Cell diagonals: used for both shear and surface normals
            d1 = x[:, 1:, 1:] - x[:, :-1, :-1]
            d2 = x[:, 1:, :-1] - x[:, :-1, 1:]
            s1 = _diagonal_force(d1, v[:, 1:, 1:] - v[:, :-1, :-1])
            s2 = _diagonal_force(d2, v[:, 1:, :-1] - v[:, :-1, 1:])

            # Aerodynamics from the air velocity relative to the cloth
            area_vec = 0.5 * np.stack((
                d1[1] * d2[2] - d1[2] * d2[1],
                d1[2] * d2[0] - d1[0] * d2[2],
                d1[0] * d2[1] - d1[1] * d2[0]))
            area = np.sqrt(_dot(area_vec, area_vec))
            normal = area_vec / np.maximum(area, 1e-12)
            rel = air - _cell_mean(v)
            speed = np.sqrt(_dot(rel, rel))
            vn = _dot(rel, normal)
            sin2 = (vn / np.maximum(speed, 1e-9)) ** 2
            pressure = 0.5 * RHO * (1.8 - 0.6 * sin2) * speed * vn
            pressure = smooth_r @ pressure @ smooth_c
            drag = (0.5 * RHO * SKIN_FRICTION) * speed * area
            fa = 0.25 * (pressure * area_vec + drag * (rel - vn * normal))

            f[:, 1:, 1:] += fa - s1
            f[:, :-1, :-1] += fa + s1
            f[:, 1:, :-1] += fa - s2
            f[:, :-1, 1:] += fa + s2

            # Predict, resolve contact, then enforce thread lengths
            v += (dt / M) * f
            v[:, 0] = 0.0
            p = x + dt * v
            _collide(p, x, pairs, dt)
            p[:, 0] = top

            weft = p[:, 1:].transpose(0, 2, 1).copy()
            _project_threads(weft, compliance, pinned=False)
            p[:, 1:] = weft.transpose(0, 2, 1)
            _project_threads(p, compliance, pinned=True)
            p[:, 0] = top

            v = (p - x) / dt
            x = p
            step += 1

        frames[frame] = x.transpose(1, 2, 0)

    return frames
