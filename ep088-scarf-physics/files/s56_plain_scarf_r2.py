import numpy as np

ROWS, COLS = 144, 52
DX = 0.01                      # grid spacing, m
MASS = 0.15                    # total mass, kg
G = 9.81
RHO_AIR = 1.2

# Tuning constants
MAX_DT = 1.0 / 1000.0          # internal time step, s
CN = 1.1                       # aerodynamic pressure coefficient
CT = 0.04                      # skin friction coefficient
BEND = 0.035                   # bending stiffness (fraction per step)
SHEAR = 0.20                   # shear stiffness (fraction per step)
COMPRESS = 0.35                # relative stiffness in compression (allows wrinkles)
FIBRE_DAMP = 0.025             # velocity smoothing per step
MAX_STRAIN = 1.015             # hard limit on lengthwise stretch
THICK = 0.007                  # self-contact distance, m
TURBULENCE = 0.22              # gust amplitude relative to wind speed


def _length(d):
    return np.sqrt(np.einsum("...k,...k->...", d, d))


def _make_constraints(W):
    """Red/black groups of distance constraints, expressed as grid slices."""
    def group(sa, sb, rest, k, k_comp):
        wa, wb = W[sa], W[sb]
        s = wa + wb
        s = np.where(s > 0, s, 1.0)
        return (sa, sb, rest, k, k_comp, (wa / s)[..., None], (wb / s)[..., None])

    A = slice(None)
    structural, shear = [], []
    for o in (0, 1):
        # lengthwise threads
        structural.append(group((slice(o, ROWS - 1, 2), A),
                                (slice(o + 1, ROWS, 2), A), DX, 1.0, COMPRESS))
        # crosswise threads
        structural.append(group((A, slice(o, COLS - 1, 2)),
                                (A, slice(o + 1, COLS, 2)), DX, 0.95, COMPRESS))
        # both diagonals
        r0, r1 = slice(o, ROWS - 1, 2), slice(o + 1, ROWS, 2)
        left, right = slice(0, COLS - 1), slice(1, COLS)
        diag = DX * np.sqrt(2.0)
        shear.append(group((r0, left), (r1, right), diag, SHEAR, SHEAR * 0.6))
        shear.append(group((r0, right), (r1, left), diag, SHEAR, SHEAR * 0.6))

    # Coarse "tether" constraints: speed up transmission of tension (stretch only).
    coarse = []
    span = 8
    for phase in (0, span):
        for s0 in range(phase, ROWS - span, 2 * span):
            n = min(span, ROWS - span - s0)
            coarse.append(group((slice(s0, s0 + n), A),
                                (slice(s0 + span, s0 + span + n), A),
                                span * DX * 1.005, 0.8, 0.0))
    return structural, shear, coarse


def _project(X, groups):
    for sa, sb, rest, k, k_comp, fa, fb in groups:
        a, b = X[sa], X[sb]            # views into X
        d = b - a
        ln = np.maximum(_length(d), 1e-9)
        c = 1.0 - rest / ln
        c *= np.where(c > 0, k, k_comp)
        d *= c[..., None]
        a += fa * d
        b -= fb * d


def _bend(X):
    """Momentum-conserving smoothing of curvature along both thread directions."""
    for Y in (X, X.transpose(1, 0, 2)):
        c = Y[2:] - 2.0 * Y[1:-1] + Y[:-2]
        c *= BEND / 6.0
        delta = np.zeros_like(Y)
        delta[:-2] -= c
        delta[1:-1] += 2.0 * c
        delta[2:] -= c
        delta[0] = 0.0 if Y.shape[0] == ROWS else delta[0]
        Y += delta


def _aero(X, V, wind, area, dt):
    """Apply air forces to V. The normal part is treated semi-implicitly."""
    tu = np.empty_like(X)
    tu[1:-1] = X[2:] - X[:-2]
    tu[0] = 2.0 * (X[1] - X[0])
    tu[-1] = 2.0 * (X[-1] - X[-2])
    tv = np.empty_like(X)
    tv[:, 1:-1] = X[:, 2:] - X[:, :-2]
    tv[:, 0] = 2.0 * (X[:, 1] - X[:, 0])
    tv[:, -1] = 2.0 * (X[:, -1] - X[:, -2])

    n = np.empty_like(X)
    n[..., 0] = tu[..., 1] * tv[..., 2] - tu[..., 2] * tv[..., 1]
    n[..., 1] = tu[..., 2] * tv[..., 0] - tu[..., 0] * tv[..., 2]
    n[..., 2] = tu[..., 0] * tv[..., 1] - tu[..., 1] * tv[..., 0]
    n /= np.maximum(_length(n), 1e-12)[..., None]

    rel = wind - V
    speed = _length(rel)
    vn = np.einsum("...k,...k->...", rel, n)
    base = 0.5 * RHO_AIR * area * speed * dt / (MASS / (ROWS * COLS))
    kn = CN * base
    kt = CT * base
    tangential = rel - vn[..., None] * n
    V += (kn / (1.0 + kn) * vn)[..., None] * n + kt[..., None] * tangential


class _Gusts:
    """Deterministic turbulent eddies carried downstream by the mean wind."""

    def __init__(self, speed):
        rng = np.random.default_rng(7)
        count = 7
        self.speed = speed
        wavelength = np.geomspace(1.2, 0.18, count)
        direction = rng.normal(size=(count, 3))
        direction[:, 0] = np.abs(direction[:, 0]) + 0.8
        direction /= np.linalg.norm(direction, axis=1)[:, None]
        self.k = direction * (2.0 * np.pi / wavelength)[:, None]
        amp = rng.normal(size=(count, 3))
        amp /= np.linalg.norm(amp, axis=1)[:, None]
        amp *= ((wavelength / wavelength[0]) ** 0.33)[:, None]
        self.amp = amp * TURBULENCE * speed / np.sqrt(count * 0.35)
        self.omega = self.k[:, 0] * speed * 0.85 + rng.uniform(-2.0, 2.0, count)
        self.phase = rng.uniform(0.0, 2.0 * np.pi, count)

    def __call__(self, X, t):
        ramp = min(1.0, t / 0.35)
        ramp = ramp * ramp * (3.0 - 2.0 * ramp)
        arg = X @ self.k.T - self.omega * t + self.phase
        wind = np.sin(arg) @ self.amp
        wind[..., 0] += self.speed * (1.0 + 0.12 * np.sin(2.3 * t) + 0.08 * np.sin(5.1 * t + 1.0))
        return wind * ramp


def _find_pairs(P, radius):
    """Spatial hashing: all non-neighbouring point pairs closer than radius."""
    cell = np.floor(P / radius).astype(np.int64)
    cell -= cell.min(axis=0) - 1
    dims = cell.max(axis=0) + 2
    key = (cell[:, 0] * dims[1] + cell[:, 1]) * dims[2] + cell[:, 2]
    order = np.argsort(key, kind="stable")
    skey = key[order]
    firsts, seconds = [], []
    for ox in (0, 1):
        for oy in (-1, 0, 1):
            for oz in (-1, 0, 1):
                if (ox, oy, oz) < (0, 0, 0):
                    continue            # visit each cell pair once
                target = skey + (ox * dims[1] + oy) * dims[2] + oz
                lo = np.searchsorted(skey, target, "left")
                cnt = np.searchsorted(skey, target, "right") - lo
                total = int(cnt.sum())
                if total == 0:
                    continue
                src = np.repeat(np.arange(len(P)), cnt)
                start = np.repeat(lo - (np.cumsum(cnt) - cnt), cnt)
                dst = start + np.arange(total)
                if (ox, oy, oz) == (0, 0, 0):
                    keep = dst > src
                    src, dst = src[keep], dst[keep]
                firsts.append(order[src])
                seconds.append(order[dst])
    a = np.concatenate(firsts)
    b = np.concatenate(seconds)
    far = (np.abs(a // COLS - b // COLS) > 2) | (np.abs(a % COLS - b % COLS) > 2)
    a, b = a[far], b[far]
    d = P[b] - P[a]
    near = np.einsum("ij,ij->i", d, d) < radius * radius
    return a[near], b[near]


def _self_collide(X, V, pairs, dt):
    a, b = pairs
    if a.size == 0:
        return
    P = X.reshape(-1, 3)
    d = P[b] - P[a]
    ln = _length(d)
    hit = ln < THICK
    if not hit.any():
        return
    a, b, d, ln = a[hit], b[hit], d[hit], np.maximum(ln[hit], 1e-9)
    push = d * (0.5 * (THICK - ln) / ln)[:, None]
    # friction: partially equalise the velocities of touching points
    Vf = V.reshape(-1, 3)
    slide = (Vf[b] - Vf[a]) * (0.08 * dt)
    push -= slide
    idx = np.concatenate((a, b))
    val = np.concatenate((-push, push))
    n = len(P)
    hits = np.maximum(np.bincount(idx, minlength=n), 1)
    for k in range(3):
        corr = np.bincount(idx, weights=val[:, k], minlength=n) / hits
        corr[:COLS] = 0.0
        P[:, k] += corr


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres."""
    n_frames = int(duration * fps)
    substeps = max(1, int(np.ceil(1.0 / (fps * MAX_DT))))
    dt = 1.0 / (fps * substeps)

    X = np.zeros((ROWS, COLS, 3))
    X[..., 1] = DX * np.arange(COLS)[None, :]
    X[..., 2] = -DX * np.arange(ROWS)[:, None]
    V = np.zeros_like(X)
    pins = X[0].copy()
    out = np.empty((n_frames + 1, ROWS, COLS, 3))
    out[0] = X

    W = np.ones((ROWS, COLS))
    W[0] = 0.0
    structural, shear, coarse = _make_constraints(W)

    # area represented by each point (half at edges, matching the 51 x 143 cm sheet)
    wr = np.ones(ROWS)
    wr[[0, -1]] = 0.5
    wc = np.ones(COLS)
    wc[[0, -1]] = 0.5
    area = np.outer(wr, wc) * DX * DX

    gusts = _Gusts(float(wind_speed))
    tether = (np.arange(1, ROWS) * DX * 1.008)[:, None]
    limit = DX * MAX_STRAIN
    pole_radius = 0.006
    pairs = None
    wind = None
    step = 0

    for frame in range(1, n_frames + 1):
        for _ in range(substeps):
            t = step * dt
            if step % 4 == 0:
                wind = gusts(X, t)
            V[..., 2] -= G * dt
            if step % 2 == 0:
                _aero(X, V, wind, area, 2.0 * dt)
            V[0] = 0.0

            # limit speed for robustness
            sp = _length(V)
            vmax = 6.0 + 2.5 * abs(wind_speed)
            if sp.max() > vmax:
                V *= np.minimum(1.0, vmax / np.maximum(sp, 1e-9))[..., None]

            old = X.copy()
            X += dt * V

            _bend(X)
            X[0] = pins
            _project(X, shear)
            _project(X, coarse)
            _project(X, structural)

            # long-range attachment to the pole
            d = X[1:] - pins[None]
            ln = np.maximum(_length(d), 1e-9)
            X[1:] = pins[None] + d * np.minimum(1.0, tether / ln)[..., None]

            if step % 10 == 0:
                pairs = _find_pairs(X.reshape(-1, 3), THICK * 2.0)
            if step % 2 == 0:
                _self_collide(X, V, pairs, 1.0)

            # the pole itself (a thin rod along y through the pinned edge)
            px, pz = X[3:, :, 0], X[3:, :, 2]
            r2 = px * px + pz * pz
            inside = r2 < pole_radius * pole_radius
            if inside.any():
                s = pole_radius / np.sqrt(np.maximum(r2[inside], 1e-12))
                px[inside] *= s
                pz[inside] *= s

            # top-down strain limiting of the lengthwise threads
            prev = X[0]
            for i in range(1, ROWS):
                row = X[i]
                e = row - prev
                l2 = (e * e) @ np.ones(3)
                if l2.max() > limit * limit:
                    s = np.minimum(1.0, limit / np.sqrt(np.maximum(l2, 1e-18)))
                    row[:] = prev + e * s[:, None]
                prev = row

            X[0] = pins
            V = (X - old) / dt

            # internal friction: damps relative motion only
            lap = np.zeros_like(V)
            dv = V[1:] - V[:-1]
            lap[:-1] += dv
            lap[1:] -= dv
            dv = V[:, 1:] - V[:, :-1]
            lap[:, :-1] += dv
            lap[:, 1:] -= dv
            V += FIBRE_DAMP * 2.0 * lap * 0.5
            V[0] = 0.0
            step += 1
        out[frame] = X

    return out
