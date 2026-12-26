import numpy as np

ROWS, COLS = 144, 52
H = 0.01                      # grid spacing (m)
MASS = 0.15 / (ROWS * COLS)   # mass per point (kg)
GRAVITY = np.array([0.0, 0.0, -9.81])

RHO_AIR = 1.2
C_NORMAL = 1.1                # pressure drag on the face of the cloth
C_SKIN = 0.06                 # skin friction (wool is fuzzy)

THICKNESS = 0.007             # minimum separation for self-contact (m)
SEARCH_RADIUS = 0.013         # broad-phase radius (m)
POLE_RADIUS = 0.006


def _dot(a, b):
    return np.einsum("...k,...k->...", a, b)


def _solve_chains(x, w, rest):
    """Exact Newton step for inextensible chains.

    x: (n_points, n_chains, 3), modified in place. w: inverse mass, 0 or 1.
    Solves (J W J^T) lambda = -C, which is tridiagonal for each chain.
    """
    d = x[1:] - x[:-1]
    length = np.sqrt(_dot(d, d)) + 1e-12
    n = d / length[..., None]
    diag = w[1:] + w[:-1] + 1e-5
    off = -w[1:-1] * _dot(n[1:], n[:-1])
    rhs = rest - length

    # Thomas algorithm, vectorised across chains
    m = len(diag)
    c = np.empty_like(off)
    y = np.empty_like(rhs)
    piv = diag[0]
    y[0] = rhs[0] / piv
    for k in range(1, m):
        o = off[k - 1]
        c[k - 1] = o / piv
        piv = diag[k] - o * c[k - 1]
        y[k] = (rhs[k] - o * y[k - 1]) / piv
    for k in range(m - 2, -1, -1):
        y[k] -= c[k] * y[k + 1]

    impulse = n * y[..., None]
    x[:-1] -= w[:-1, :, None] * impulse
    x[1:] += w[1:, :, None] * impulse


def _solve_shear(x, w, stiffness):
    rest = H * np.sqrt(2.0)
    left, right = slice(None, -1), slice(1, None)
    for ca, cb in ((left, right), (right, left)):     # both diagonals
        for parity in (0, 1):                         # independent sets
            top = slice(parity, ROWS - 1, 2)
            bot = slice(parity + 1, ROWS, 2)
            a, b = x[top, ca], x[bot, cb]             # views
            wa, wb = w[top, ca], w[bot, cb]
            d = b - a
            length = np.sqrt(_dot(d, d)) + 1e-12
            s = stiffness * (length - rest) / (length * (wa + wb + 1e-12))
            corr = d * s[..., None]
            a += wa[..., None] * corr
            b -= wb[..., None] * corr


def _solve_bending(x, w, span, stiffness):
    """Pull each point towards the midpoint of its neighbours (momentum preserving)."""
    for axis in (0, 1):
        y = x if axis == 0 else x.swapaxes(0, 1)
        wy = w if axis == 0 else w.swapaxes(0, 1)
        a, b, c = y[:-2 * span], y[span:-span], y[2 * span:]
        corr = (b - 0.5 * (a + c)) * (stiffness / 1.5)
        delta = np.zeros_like(y)
        delta[span:-span] -= corr
        delta[:-2 * span] += 0.5 * corr
        delta[2 * span:] += 0.5 * corr
        y += delta * wy[..., None]


_OFFSETS = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)
            if (i, j, k) >= (0, 0, 0)]


def _find_pairs(p, row, col):
    """Spatial hash: candidate self-contact pairs that are not grid neighbours."""
    base = 2048
    cell = np.floor(p / SEARCH_RADIUS).astype(np.int64) + base // 2
    key = (cell[:, 0] * base + cell[:, 1]) * base + cell[:, 2]
    order = np.argsort(key, kind="stable")
    skey = key[order]
    index = np.arange(len(p))
    first, second = [], []
    for off in _OFFSETS:
        target = skey + (off[0] * base + off[1]) * base + off[2]
        lo = np.searchsorted(skey, target, "left")
        count = np.searchsorted(skey, target, "right") - lo
        total = int(count.sum())
        if total == 0:
            continue
        a = np.repeat(index, count)
        b = np.arange(total) + np.repeat(lo - np.cumsum(count) + count, count)
        if off == (0, 0, 0):
            keep = b > a
            a, b = a[keep], b[keep]
        a, b = order[a], order[b]
        far = (np.abs(row[a] - row[b]) > 2) | (np.abs(col[a] - col[b]) > 2)
        a, b = a[far], b[far]
        d = p[a] - p[b]
        near = _dot(d, d) < SEARCH_RADIUS ** 2
        first.append(a[near])
        second.append(b[near])
    if not first:
        empty = np.zeros(0, dtype=np.int64)
        return empty, empty
    return np.concatenate(first), np.concatenate(second)


def _collide(p, prev, w, a, b):
    """Separate touching points and apply some friction between them."""
    if len(a) == 0:
        return
    d = p[a] - p[b]
    dist2 = _dot(d, d)
    hit = dist2 < THICKNESS ** 2
    if not hit.any():
        return
    a, b, d = a[hit], b[hit], d[hit]
    dist = np.sqrt(dist2[hit]) + 1e-9
    wa, wb = w[a], w[b]
    inv = 1.0 / (wa + wb + 1e-12)
    corr = d * ((THICKNESS - dist) / dist * inv)[:, None]
    slide = (p[a] - prev[a]) - (p[b] - prev[b])
    corr -= 0.08 * slide * inv[:, None]
    n = len(p)
    contacts = np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
    scale = w / np.maximum(1.0, 0.6 * contacts)
    for k in range(3):
        delta = (np.bincount(a, corr[:, k] * wa, n)
                 - np.bincount(b, corr[:, k] * wb, n))
        p[:, k] += delta * scale


def _wind_field(x, t, speed):
    """Mean flow along +x with gusts and eddies carried downstream."""
    px, py, pz = x[..., 0], x[..., 1], x[..., 2]
    s = speed * t - px      # frozen turbulence moving with the wind
    u = (1.0
         + 0.18 * np.sin(2.3 * s + 1.7 * py + 0.9 * pz)
         + 0.10 * np.sin(7.1 * s - 6.0 * py + 4.0 * pz + 1.3))
    v = (0.13 * np.sin(3.7 * s + 2.0 * pz + 5.0 * py + 0.4)
         + 0.07 * np.sin(9.3 * s - 8.0 * pz + 2.1))
    q = (0.11 * np.sin(4.9 * s + 7.0 * py + 2.7)
         + 0.07 * np.sin(11.0 * s + 11.0 * py - 3.0 * pz))
    ramp = min(1.0, t / 0.4)
    ramp = ramp * ramp * (3.0 - 2.0 * ramp)
    return np.stack((u, v, q), axis=-1) * (speed * ramp)


def _apply_aero(x, vel, t, dt, wind_speed):
    du = np.empty_like(x)
    dv = np.empty_like(x)
    du[:, 1:-1] = x[:, 2:] - x[:, :-2]
    du[:, 0] = 2 * (x[:, 1] - x[:, 0])
    du[:, -1] = 2 * (x[:, -1] - x[:, -2])
    dv[1:-1] = x[2:] - x[:-2]
    dv[0] = 2 * (x[1] - x[0])
    dv[-1] = 2 * (x[-1] - x[-2])
    n = np.empty_like(x)
    for k in range(3):
        i, j = (k + 1) % 3, (k + 2) % 3
        n[..., k] = du[..., i] * dv[..., j] - du[..., j] * dv[..., i]
    n /= np.sqrt(_dot(n, n))[..., None] + 1e-12

    rel = _wind_field(x, t, wind_speed) - vel
    vn = _dot(rel, n)
    tangent = rel - n * vn[..., None]
    k_aero = 0.5 * RHO_AIR * H * H / MASS * dt
    kn = k_aero * C_NORMAL * np.abs(vn)
    kt = k_aero * C_SKIN * np.sqrt(_dot(rel, rel))
    # semi-implicit drag: can never overshoot the air velocity
    vel += n * (vn * kn / (1 + kn))[..., None]
    vel += tangent * (kt / (1 + kt))[..., None]


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    n_frames = int(duration * fps)
    substeps = max(1, int(np.ceil(360.0 / fps)))
    dt = 1.0 / (fps * substeps)

    row, col = np.meshgrid(np.arange(ROWS), np.arange(COLS), indexing="ij")
    x = np.zeros((ROWS, COLS, 3))
    x[..., 1] = H * col
    x[..., 2] = -H * row
    pins = x[0].copy()
    vel = np.zeros_like(x)

    w = np.ones((ROWS, COLS))
    w[0] = 0.0
    w_flat = w.ravel()
    row_flat, col_flat = row.ravel(), col.ravel()
    max_reach = (H * row)[1:]

    frames = np.empty((n_frames + 1, ROWS, COLS, 3))
    frames[0] = x
    pair_a = pair_b = None

    step = 0
    for frame in range(1, n_frames + 1):
        for _ in range(substeps):
            t = step * dt
            vel += GRAVITY * dt
            _apply_aero(x, vel, t, dt, wind_speed)
            vel[0] = 0.0
            prev = x.copy()
            x += vel * dt

            _solve_bending(x, w, 1, 0.07)
            _solve_bending(x, w, 3, 0.015)
            _solve_shear(x, w, 0.18)

            if step % 3 == 0:
                pair_a, pair_b = _find_pairs(x.reshape(-1, 3), row_flat, col_flat)

            for it in range(2):
                _solve_chains(x, w, H)                       # lengthwise
                weft = x[1:].swapaxes(0, 1)                  # view
                _solve_chains(weft, w[1:].T, H)              # crosswise

                # long-range tethers: no point can be further from its pin
                # than the length of fabric between them
                d = x[1:] - pins
                dist = np.sqrt(_dot(d, d))
                scale = np.minimum(1.0, max_reach / (dist + 1e-12))
                x[1:] = pins + d * scale[..., None]

                if it == 0:
                    _collide(x.reshape(-1, 3), prev.reshape(-1, 3),
                             w_flat, pair_a, pair_b)
                    # the pole (axis along y through the top edge)
                    lower = x[3:]
                    r = np.hypot(lower[..., 0], lower[..., 2])
                    inside = (r < POLE_RADIUS) & (lower[..., 1] > -0.005) \
                        & (lower[..., 1] < H * (COLS - 1) + 0.005)
                    if inside.any():
                        push = POLE_RADIUS / (r[inside] + 1e-9)
                        lower[..., 0][inside] *= push
                        lower[..., 2][inside] *= push

            x[0] = pins
            vel = (x - prev) / dt

            # internal fibre friction: damps point-to-point jitter only,
            # leaving rigid motion and large waves essentially untouched
            lap = np.zeros_like(vel)
            dr = vel[1:] - vel[:-1]
            dc = vel[:, 1:] - vel[:, :-1]
            lap[:-1] += dr
            lap[1:] -= dr
            lap[:, :-1] += dc
            lap[:, 1:] -= dc
            vel += 0.04 * lap

            # safety limit against rare contact spikes
            speed = np.sqrt(_dot(vel, vel))
            limit = 3.0 * abs(wind_speed) + 6.0
            vel *= np.minimum(1.0, limit / (speed + 1e-12))[..., None]
            vel[0] = 0.0
            step += 1
        frames[frame] = x

    return frames
