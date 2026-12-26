"""Wool scarf in the wind: inextensible-thread position-based cloth (numpy only)."""
import numpy as np

NR, NC = 144, 52
H = 0.01                      # grid spacing, m
MASS = 0.15 / (NR * NC)       # mass per point, kg
G = 9.81
RHO = 1.2                     # air density, kg/m^3
CN = 1.4                      # normal (pressure) force coefficient
CF = 0.025                    # skin friction coefficient (fuzzy wool)
BEND = 2.0e-5                 # bending rigidity, N*m
BEND_DAMP = 0.012             # internal damping of curvature rate
THICK = 0.0075                # self-collision distance, m
SEARCH = 0.012                # collision candidate radius, m
SUB_HZ = 900


def _dot(a, b):
    return a[..., 0] * b[..., 0] + a[..., 1] * b[..., 1] + a[..., 2] * b[..., 2]


def _cross(a, b):
    out = np.empty_like(a)
    out[..., 0] = a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1]
    out[..., 1] = a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2]
    out[..., 2] = a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    return out


def _solve_threads(p, w):
    """Newton step making every segment of the chains p[:, m] have length H.

    p: (n, m, 3), modified in place; w: (n, m) relative inverse masses.
    Solves the tridiagonal system (J W J^T) lambda = -C for all chains at once.
    """
    d = p[1:] - p[:-1]
    length = np.sqrt(_dot(d, d))
    n = d / np.maximum(length, 1e-9)[..., None]
    rhs = H - length
    diag = (w[1:] + w[:-1]) * (1.0 + 1e-7) + 1e-9
    off = -w[1:-1] * _dot(n[:-1], n[1:])
    K = rhs.shape[0]
    cp = np.empty_like(off)
    lam = np.empty_like(rhs)
    cp[0] = off[0] / diag[0]
    lam[0] = rhs[0] / diag[0]
    for k in range(1, K):
        a = off[k - 1]
        inv = 1.0 / (diag[k] - a * cp[k - 1])
        lam[k] = (rhs[k] - a * lam[k - 1]) * inv
        if k < K - 1:
            cp[k] = off[k] * inv
    for k in range(K - 2, -1, -1):
        lam[k] -= cp[k] * lam[k + 1]
    imp = n * lam[..., None]
    p[:-1] -= imp * w[:-1, :, None]
    p[1:] += imp * w[1:, :, None]


def _solve_shear(x, w, stiffness):
    """Soft diagonal constraints, Gauss-Seidel in independent row batches."""
    rest = H * np.sqrt(2.0)
    for ja, jb in ((slice(0, -1), slice(1, None)), (slice(1, None), slice(0, -1))):
        for par in (0, 1):
            ra = slice(par, NR - 1, 2)
            rb = slice(par + 1, NR, 2)
            a, b = x[ra, ja], x[rb, jb]          # views into x
            wa, wb = w[ra, ja], w[rb, jb]
            d = b - a
            length = np.sqrt(_dot(d, d))
            s = stiffness * (length - rest) / (np.maximum(length, 1e-9) * (wa + wb + 1e-12))
            corr = d * s[..., None]
            a += corr * wa[..., None]
            b -= corr * wb[..., None]


def _bending(pos, delta):
    """Momentum-conserving bending (plus damping) from second differences."""
    out = np.zeros_like(pos)
    q = pos * (BEND * (1.0 / SUB_HZ) ** 2 / (H * H * MASS)) + delta * BEND_DAMP
    c = q[:-2] - 2.0 * q[1:-1] + q[2:]           # along the length
    out[:-2] -= c
    out[1:-1] += 2.0 * c
    out[2:] -= c
    c = q[:, :-2] - 2.0 * q[:, 1:-1] + q[:, 2:]  # across the width
    out[:, :-2] -= c
    out[:, 1:-1] += 2.0 * c
    out[:, 2:] -= c
    return out


def _find_pairs(flat, rows, cols):
    """Spatial-hash search for nearby points that are not grid neighbours."""
    c = np.floor(flat / SEARCH).astype(np.int64)
    c -= c.min(axis=0) - 1
    dims = c.max(axis=0) + 2
    key = (c[:, 0] * dims[1] + c[:, 1]) * dims[2] + c[:, 2]
    order = np.argsort(key, kind="stable")
    skey = key[order]
    skey_query = skey                             # sorted queries are faster
    pa, pb = [], []
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            for oz in (-1, 0, 1):
                if (ox, oy, oz) < (0, 0, 0):
                    continue
                target = skey_query + (ox * dims[1] + oy) * dims[2] + oz
                lo = np.searchsorted(skey, target, "left")
                cnt = np.searchsorted(skey, target, "right") - lo
                total = int(cnt.sum())
                if total == 0:
                    continue
                a = np.repeat(order, cnt)
                start = np.repeat(lo - (np.cumsum(cnt) - cnt), cnt)
                b = order[start + np.arange(total)]
                keep = (np.abs(rows[a] - rows[b]) > 2) | (np.abs(cols[a] - cols[b]) > 2)
                if (ox, oy, oz) == (0, 0, 0):
                    keep &= a < b
                a, b = a[keep], b[keep]
                d = flat[b] - flat[a]
                near = _dot(d, d) < SEARCH * SEARCH
                pa.append(a[near])
                pb.append(b[near])
    if not pa:
        empty = np.zeros(0, dtype=np.int64)
        return empty, empty
    return np.concatenate(pa), np.concatenate(pb)


def _collide(flat, a, b):
    if a.size == 0:
        return
    d = flat[b] - flat[a]
    dist2 = _dot(d, d)
    hit = dist2 < THICK * THICK
    if not hit.any():
        return
    a, b, d = a[hit], b[hit], d[hit]
    dist = np.sqrt(dist2[hit])
    corr = d * (0.5 * (THICK - dist) / np.maximum(dist, 1e-9))[:, None]
    n = flat.shape[0]
    count = np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
    # A common relaxation factor per pair keeps the two impulses equal and opposite.
    corr /= np.sqrt(np.maximum(count[a], count[b]))[:, None]
    for k in range(3):
        flat[:, k] += (np.bincount(b, corr[:, k], minlength=n)
                       - np.bincount(a, corr[:, k], minlength=n))


def _make_gusts(wind_speed):
    """Divergence-free travelling Fourier modes, carried along by the mean wind."""
    rng = np.random.default_rng(7)
    n = 10
    wavelength = np.geomspace(0.25, 1.4, n)
    kdir = rng.normal(size=(n, 3))
    kdir /= np.linalg.norm(kdir, axis=1)[:, None]
    k = kdir * (2.0 * np.pi / wavelength)[:, None]
    amp = np.cross(kdir, rng.normal(size=(n, 3)))
    amp /= np.linalg.norm(amp, axis=1)[:, None]
    amp *= 0.12 * abs(wind_speed) * np.sqrt(2.0 / n)
    phase = rng.uniform(0.0, 2.0 * np.pi, n)
    # each mode also evolves slowly on its own
    omega = k[:, 0] * wind_speed + rng.uniform(-3.0, 3.0, n)
    return k, amp, phase, omega


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Positions (frames, 144, 52, 3) in metres, one frame every 1/fps seconds."""
    n_frames = int(duration * fps) + 1
    substeps = max(1, int(np.ceil(SUB_HZ / fps)))
    dt = 1.0 / (fps * substeps)

    rows, cols = np.meshgrid(np.arange(NR), np.arange(NC), indexing="ij")
    x = np.zeros((NR, NC, 3))
    x[..., 1] = H * cols
    x[..., 2] = -H * rows
    pinned = x[0].copy()
    v = np.zeros_like(x)
    w = np.ones((NR, NC))
    w[0] = 0.0
    rows, cols = rows.ravel(), cols.ravel()

    out = np.empty((n_frames, NR, NC, 3))
    out[0] = x
    gk, gamp, gphase, gomega = _make_gusts(wind_speed)
    pa = pb = np.zeros(0, dtype=np.int64)
    air = None
    step = 0

    for frame in range(1, n_frames):
        for _ in range(substeps):
            t = step * dt
            # ---- aerodynamic forces on each grid cell ----
            if step % 4 == 0:
                centre = 0.25 * (x[:-1, :-1] + x[1:, :-1] + x[:-1, 1:] + x[1:, 1:])
                gust = np.sin(centre @ gk.T - gomega * t + gphase) @ gamp
                ramp = min(1.0, (t + 4 * dt) / 0.25)
                air = ramp * (gust + np.array([wind_speed, 0.0, 0.0]))
            vc = 0.25 * (v[:-1, :-1] + v[1:, :-1] + v[:-1, 1:] + v[1:, 1:])
            rel = air - vc
            if wind_speed == 0:
                rel = -vc
            normal = _cross(x[1:, 1:] - x[:-1, :-1], x[1:, :-1] - x[:-1, 1:])
            twice_area = np.sqrt(_dot(normal, normal))
            normal /= np.maximum(twice_area, 1e-12)[..., None]
            area = 0.5 * twice_area
            vn = _dot(rel, normal)[..., None]
            speed = np.sqrt(_dot(rel, rel))[..., None]
            force = (0.5 * RHO * area)[..., None] * speed * (
                CN * vn * normal + CF * (rel - vn * normal))
            quarter = force * (0.25 / MASS)
            acc = np.zeros_like(x)
            acc[:-1, :-1] += quarter
            acc[1:, :-1] += quarter
            acc[:-1, 1:] += quarter
            acc[1:, 1:] += quarter
            acc[..., 2] -= G

            # ---- predict ----
            prev = x.copy()
            bend = _bending(prev, v * dt)
            v += dt * acc
            x += dt * v + bend
            x[0] = pinned

            # ---- self collision ----
            flat = x.reshape(-1, 3)               # view
            if step % 6 == 0:
                pa, pb = _find_pairs(flat, rows, cols)
            _collide(flat, pa, pb)
            x[0] = pinned

            # ---- fabric constraints ----
            for _it in range(2):
                _solve_shear(x, w, 0.15)
                _solve_threads(x[1:].swapaxes(0, 1), w[1:].T)   # weft
                _solve_threads(x, w)                            # warp

            # ---- the pole itself is solid (thin rod along y) ----
            lower = x[2:]
            r = np.hypot(lower[..., 0], lower[..., 2])
            inside = (r < 0.006) & (lower[..., 1] > -0.005) & (lower[..., 1] < 0.515)
            if inside.any():
                scale = 0.006 / np.maximum(r[inside], 1e-9)
                pts = lower[inside]
                pts[:, 0] *= scale
                pts[:, 2] *= scale
                lower[inside] = pts

            v = (x - prev) / dt
            # safety limit, far above any speed expected in normal winds
            vmax = 10.0 + 4.0 * abs(wind_speed)
            vmag = np.sqrt(_dot(v, v))
            fast = vmag > vmax
            if fast.any():
                v[fast] *= (vmax / vmag[fast])[:, None]
            v[0] = 0.0
            step += 1
        out[frame] = x
    return out
