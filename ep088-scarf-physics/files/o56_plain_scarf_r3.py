import math
import numpy as np

ROWS, COLS = 144, 52
H = 0.01                       # grid spacing [m]
MASS = 0.15 / (ROWS * COLS)    # mass per point [kg]
G = 9.81

RHO_AIR = 1.2
C_NORMAL = 1.2                 # pressure drag coefficient
C_TANGENT = 0.04               # skin friction coefficient
TURBULENCE = 0.15              # gust intensity relative to wind speed

K_STRETCH = 4000.0             # thread stiffness [N/m]
K_SHEAR = 30.0                 # diagonal (shear) stiffness [N/m]
BEND = 2.0e-5                  # bending rigidity [N m]
BEND_DAMP = 0.002              # bending damping time [s]

THICKNESS = 0.009              # minimum distance between non-adjacent points
SEARCH = 0.015                 # collision candidate radius
FRICTION = 0.3
REFRESH = 4                    # substeps between gust / collision-list updates


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _solve_tridiagonal(b, e, d):
    """Batched symmetric tridiagonal solve along axis 0 (cyclic reduction)."""
    n = b.shape[0]
    if n == 1:
        return d / b
    m = n // 2
    mr = (n - 1) // 2
    ib = 1.0 / b[0::2]
    de = d[0::2]
    el = e[0::2]
    er = e[1::2]
    fl = el * ib[:m]
    fr = er * ib[1:]
    b2 = b[1::2] - el * fl
    d2 = d[1::2] - fl * de[:m]
    b2[:mr] -= er * fr
    d2[:mr] -= fr * de[1:]
    e2 = -fr[:m - 1] * el[1:]
    xo = _solve_tridiagonal(b2, e2, d2)
    r = de.copy()
    r[:m] -= el * xo
    r[1:] -= er * xo[:mr]
    out = np.empty_like(d)
    out[0::2] = r * ib
    out[1::2] = xo
    return out


def _project_threads(x, eps, pinned):
    """Solve all length constraints of each thread simultaneously.
    x has shape (3, points along thread, threads) and is changed in place."""
    d = x[:, 1:] - x[:, :-1]
    length = np.sqrt(_dot(d, d)) + 1e-12
    n = d / length
    b = np.full_like(length, 2.0 + eps)
    if pinned:
        b[0] = 1.0 + eps
    e = -_dot(n[:, :-1], n[:, 1:])
    p = n * _solve_tridiagonal(b, e, length - H)
    x[:, 1:] -= p
    if pinned:
        x[:, 1:-1] += p[:, 1:]
    else:
        x[:, :-1] += p


def _project_shear(x, stiffness):
    rest = H * math.sqrt(2.0)
    for start in (0, 1):
        upper = x[:, start:ROWS - 1:2]
        lower = x[:, start + 1::2]
        for a, b in ((upper[:, :, :-1], lower[:, :, 1:]),
                     (upper[:, :, 1:], lower[:, :, :-1])):
            d = b - a
            length = np.sqrt(_dot(d, d)) + 1e-12
            d *= 0.5 * stiffness * (1.0 - rest / length)
            a += d
            b -= d


def _bending_force(y):
    """Force from the squared-curvature energy along both thread directions."""
    k = BEND / (H * H)
    f = np.zeros_like(y)
    c = k * (y[:, :-2] - 2.0 * y[:, 1:-1] + y[:, 2:])
    f[:, :-2] -= c
    f[:, 1:-1] += 2.0 * c
    f[:, 2:] -= c
    c = k * (y[:, :, :-2] - 2.0 * y[:, :, 1:-1] + y[:, :, 2:])
    f[:, :, :-2] -= c
    f[:, :, 1:-1] += 2.0 * c
    f[:, :, 2:] -= c
    return f


def _area_vectors(x):
    """Normal vector at each point, with length equal to its share of area."""
    u = np.empty_like(x)
    w = np.empty_like(x)
    u[:, 1:-1] = 0.5 * (x[:, 2:] - x[:, :-2])
    u[:, 0] = 0.5 * (x[:, 1] - x[:, 0])
    u[:, -1] = 0.5 * (x[:, -1] - x[:, -2])
    w[:, :, 1:-1] = 0.5 * (x[:, :, 2:] - x[:, :, :-2])
    w[:, :, 0] = 0.5 * (x[:, :, 1] - x[:, :, 0])
    w[:, :, -1] = 0.5 * (x[:, :, -1] - x[:, :, -2])
    a = np.empty_like(x)
    a[0] = u[1] * w[2] - u[2] * w[1]
    a[1] = u[2] * w[0] - u[0] * w[2]
    a[2] = u[0] * w[1] - u[1] * w[0]
    return a


def _wind_acceleration(x, v, air, dt):
    n = _area_vectors(x)
    area = np.sqrt(_dot(n, n)) + 1e-15
    n /= area
    rel = air - v
    vn = _dot(rel, n)
    speed = np.sqrt(_dot(rel, rel))
    q = 0.5 * RHO_AIR * area / MASS
    cn = q * C_NORMAL * np.abs(vn)
    ct = q * C_TANGENT * speed
    # Semi-implicit factors keep the drag from overshooting the air velocity.
    cn /= 1.0 + 2.0 * dt * cn
    ct /= 1.0 + 2.0 * dt * ct
    return ct * rel + ((cn - ct) * vn) * n


class _Gusts:
    """Divergence-free velocity waves carried downstream by the mean wind."""

    def __init__(self, wind_speed, modes=10):
        rng = np.random.default_rng(7)
        self.wind = wind_speed
        wavelength = np.geomspace(0.35, 1.8, modes)
        direction = rng.normal(size=(modes, 3)) * np.array([0.3, 0.55, 0.45])
        direction[:, 0] += 1.0
        direction /= np.linalg.norm(direction, axis=1, keepdims=True)
        self.k = direction * (2.0 * math.pi / wavelength)[:, None]
        amp = rng.normal(size=(modes, 3))
        amp -= np.sum(amp * direction, axis=1, keepdims=True) * direction
        amp /= np.linalg.norm(amp, axis=1, keepdims=True)
        amp *= (wavelength ** (1.0 / 3.0))[:, None]
        target = 3.0 * (TURBULENCE * wind_speed) ** 2
        amp *= math.sqrt(target / (0.5 * np.sum(amp ** 2)))
        self.amp = amp
        self.phase = rng.uniform(0.0, 2.0 * math.pi, modes)

    def velocity(self, x, t):
        shift = self.phase - self.k[:, 0] * self.wind * t
        s = np.sin(np.tensordot(self.k, x, axes=1) + shift[:, None, None])
        air = np.tensordot(self.amp.T, s, axes=1)
        air[0] += self.wind
        return air


def _find_pairs(p):
    """Pairs of non-adjacent points closer than SEARCH (sorted cell lists)."""
    q = np.floor((p - p.min(axis=1, keepdims=True)) / SEARCH).astype(np.int64) + 1
    ny = int(q[1].max()) + 3
    nz = int(q[2].max()) + 3
    key = (q[0] * ny + q[1]) * nz + q[2]
    order = np.argsort(key, kind="stable")
    sk = key[order]
    sp = p[:, order]
    idx = np.arange(sk.size)
    found_i, found_j = [], []
    for dx, dy in ((0, 0), (0, 1), (1, -1), (1, 0), (1, 1)):
        off = (dx * ny + dy) * nz
        if off == 0:
            start = idx + 1
        else:
            start = np.searchsorted(sk, sk + off - 1, side="left")
        stop = np.searchsorted(sk, sk + off + 1, side="right")
        count = stop - start
        total = int(count.sum())
        if total == 0:
            continue
        a = np.repeat(idx, count)
        b = np.arange(total) - np.repeat(np.cumsum(count) - count - start, count)
        d = sp[:, a] - sp[:, b]
        close = _dot(d, d) < SEARCH * SEARCH
        i = order[a[close]]
        j = order[b[close]]
        far = ((np.abs(i // COLS - j // COLS) > 1)
               | (np.abs(i % COLS - j % COLS) > 1))
        found_i.append(i[far])
        found_j.append(j[far])
    if not found_i:
        empty = np.zeros(0, dtype=np.int64)
        return empty, empty
    return np.concatenate(found_i), np.concatenate(found_j)


def _collide(x, x_old, pairs):
    """Inelastic contact with friction between separate parts of the scarf."""
    i, j = pairs
    if i.size == 0:
        return
    p = x.reshape(3, -1)
    d = p[:, i] - p[:, j]
    hit = _dot(d, d) < THICKNESS * THICKNESS
    if not hit.any():
        return
    i, j, d = i[hit], j[hit], d[:, hit]
    dist = np.sqrt(_dot(d, d)) + 1e-9
    po = x_old.reshape(3, -1)
    d_old = po[:, i] - po[:, j]
    dist_old = np.sqrt(_dot(d_old, d_old))
    n = d / dist
    depth = THICKNESS - dist
    # Stop the approach, then push apart gently so that layers do not pop.
    push = np.minimum(depth, np.maximum(dist_old - dist, 0.0) + 0.1 * depth)
    slip = d - d_old
    slip -= _dot(slip, n) * n
    slip_len = np.sqrt(_dot(slip, slip)) + 1e-12
    grip = np.minimum(1.0, FRICTION * push / slip_len)
    corr = 0.5 * (push * n - grip * slip)

    size = p.shape[1]
    count = np.bincount(i, minlength=size) + np.bincount(j, minlength=size)
    count = np.maximum(count, 1)
    for c in range(3):
        total = (np.bincount(i, weights=corr[c], minlength=size)
                 - np.bincount(j, weights=corr[c], minlength=size))
        p[c] += total / count


def simulate(duration: float = 4.0, wind_speed: float = 5.0,
             fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres,
    one frame every 1/fps s; frame 0 is the initial state."""
    n_frames = int(duration * fps)
    rate = 1200.0 * min(3.0, max(1.0, abs(wind_speed) / 10.0))
    substeps = max(1, math.ceil(rate / fps))
    dt = 1.0 / (fps * substeps)

    x = np.zeros((3, ROWS, COLS))
    x[1] = H * np.arange(COLS)[None, :]
    x[2] = -H * np.arange(ROWS)[:, None]
    v = np.zeros_like(x)
    pin = x[:, 0].copy()

    frames = np.empty((n_frames + 1, ROWS, COLS, 3))
    frames[0] = np.moveaxis(x, 0, -1)

    eps = MASS / (K_STRETCH * dt * dt)
    shear = 2.0 / (2.0 + MASS / (K_SHEAR * dt * dt))
    gusts = _Gusts(float(wind_speed))
    air = None
    pairs = None
    step = 0

    for frame in range(1, n_frames + 1):
        for _ in range(substeps):
            if step % REFRESH == 0:
                air = gusts.velocity(x, step * dt)
                pairs = _find_pairs(x.reshape(3, -1))

            # External and bending forces
            acc = _wind_acceleration(x, v, air, dt)
            acc += _bending_force(x + BEND_DAMP * v) / MASS
            acc[2] -= G
            v += dt * acc
            v[:, 0] = 0.0

            x_old = x
            x = x_old + dt * v

            # Constraints; the load-bearing lengthwise threads go last
            _project_shear(x, shear)
            _collide(x, x_old, pairs)
            x[:, 0] = pin
            _project_threads(x[:, 1:].swapaxes(1, 2), eps, pinned=False)
            _project_threads(x, eps, pinned=True)

            v = (x - x_old) / dt
            step += 1
        frames[frame] = np.moveaxis(x, 0, -1)

    return frames
