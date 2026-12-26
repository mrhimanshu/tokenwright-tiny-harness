import numpy as np

ROWS, COLS = 144, 52
H = 0.01                      # grid spacing, m
MASS = 0.15                   # total mass, kg
G = 9.81
RHO_AIR = 1.2
CN = 1.2                      # normal (pressure) force coefficient
CF = 0.03                     # skin friction, both faces
BEND_B = 2.0e-5               # bending rigidity, N m
BEND_DAMP = 3.0e-4            # internal damping of bending, N s/m
SHEAR_K = 30.0                # shear (bias) spring stiffness, N/m
THICK = 0.007                 # self-collision distance, m
SEARCH = 0.012                # neighbour search radius, m
TURB = 0.08                   # turbulence intensity


def _dot(a, b):
    return a[..., 0] * b[..., 0] + a[..., 1] * b[..., 1] + a[..., 2] * b[..., 2]


def _cross(a, b):
    out = np.empty_like(a)
    out[..., 0] = a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1]
    out[..., 1] = a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2]
    out[..., 2] = a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    return out


def _solve_chains(P, w):
    """One Newton projection of many inextensible chains.

    P: (nodes, chains, 3), modified in place. w: (nodes, chains) inverse masses.
    Each chain's linearised constraints form a tridiagonal system.
    """
    d = P[1:] - P[:-1]
    length = np.maximum(np.sqrt(_dot(d, d)), 1e-9)
    n = d / length[..., None]
    C = length - H
    diag = (w[1:] + w[:-1]) * (1.0 + 1e-6)
    off = -w[1:-1] * _dot(n[1:], n[:-1])

    K = C.shape[0]
    up = np.empty_like(off)
    lam = np.empty_like(C)
    den = diag[0]
    lam[0] = C[0] / den
    for k in range(1, K):
        o = off[k - 1]
        u = o / den
        up[k - 1] = u
        den = diag[k] - o * u
        lam[k] = (C[k] - o * lam[k - 1]) / den
    for k in range(K - 2, -1, -1):
        lam[k] -= up[k] * lam[k + 1]

    corr = n * lam[..., None]
    P[:-1] += w[:-1, :, None] * corr
    P[1:] -= w[1:, :, None] * corr


def _shear_batches():
    idx = np.arange(ROWS * COLS).reshape(ROWS, COLS)
    batches = []
    for parity in (0, 1):
        r = np.arange(parity, ROWS - 1, 2)
        batches.append((idx[r, :-1].ravel(), idx[r + 1, 1:].ravel()))
        batches.append((idx[r, 1:].ravel(), idx[r + 1, :-1].ravel()))
    return batches


def _find_pairs(P):
    """Spatial hash: close point pairs that are not neighbours in the weave."""
    n = P.shape[0]
    base = 1 << 20
    cell = np.floor(P / SEARCH).astype(np.int64) + (base >> 1)
    key = (cell[:, 0] * base + cell[:, 1]) * base + cell[:, 2]
    order = np.argsort(key, kind="stable")
    skey = key[order]
    arange = np.arange(n)
    first, second = [], []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if (dx, dy, dz) < (0, 0, 0):
                    continue
                q = skey + (dx * base + dy) * base + dz
                lo = np.searchsorted(skey, q, "left")
                cnt = np.searchsorted(skey, q, "right") - lo
                total = int(cnt.sum())
                if total == 0:
                    continue
                a = np.repeat(arange, cnt)
                b = np.arange(total) + np.repeat(lo - (np.cumsum(cnt) - cnt), cnt)
                if (dx, dy, dz) == (0, 0, 0):
                    keep = a < b
                    a, b = a[keep], b[keep]
                first.append(order[a])
                second.append(order[b])
    a = np.concatenate(first)
    b = np.concatenate(second)
    far = (np.abs(a // COLS - b // COLS) > 2) | (np.abs(a % COLS - b % COLS) > 2)
    a, b = a[far], b[far]
    d = P[b] - P[a]
    near = _dot(d, d) < SEARCH * SEARCH
    return a[near], b[near]


def _collide(P, w, a, b):
    if a.size == 0:
        return
    d = P[b] - P[a]
    r = np.sqrt(_dot(d, d))
    hit = r < THICK
    if not hit.any():
        return
    a, b, d, r = a[hit], b[hit], d[hit], np.maximum(r[hit], 1e-9)
    s = 0.5 * (THICK - r) / r / np.maximum(w[a] + w[b], 1e-12)
    push = d * s[:, None]
    n = P.shape[0]
    for c in range(3):
        delta = (np.bincount(b, push[:, c], n) - np.bincount(a, push[:, c], n)) * w
        P[:, c] += np.clip(delta, -0.5 * THICK, 0.5 * THICK)


def _make_turbulence(wind_speed):
    """Divergence-free Fourier modes carried along by the mean wind."""
    rng = np.random.default_rng(7)
    modes = []
    for wavelength in (1.3, 0.8, 0.55, 0.35, 0.25):
        k = rng.normal(size=3)
        k *= 2.0 * np.pi / wavelength / np.linalg.norm(k)
        amp = np.cross(k, rng.normal(size=3))
        amp *= TURB * wind_speed * np.sqrt(2.0 / 5.0) / np.linalg.norm(amp)
        modes.append((k, amp, rng.uniform(0, 2 * np.pi)))
    return modes


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions (frames, 144, 52, 3) in metres; frame 0 is the initial state."""
    n_frames = int(duration * fps)
    substeps = max(1, int(np.ceil(600.0 / fps)))
    dt = 1.0 / (fps * substeps)
    N = ROWS * COLS
    m = MASS / N

    X = np.zeros((ROWS, COLS, 3))
    X[..., 1] = H * np.arange(COLS)[None, :]
    X[..., 2] = -H * np.arange(ROWS)[:, None]
    V = np.zeros_like(X)
    W = np.full((ROWS, COLS), 1.0 / m)
    W[0] = 0.0
    P_flat_w = W.ravel()

    out = np.empty((n_frames + 1, ROWS, COLS, 3))
    out[0] = X

    shear = [(a, b, P_flat_w[a], P_flat_w[b]) for a, b in _shear_batches()]
    shear_alpha = 1.0 / (SHEAR_K * dt * dt)
    shear_rest = H * np.sqrt(2.0)
    bend_k = BEND_B / (H * H)

    turb = _make_turbulence(wind_speed)
    wind = np.array([wind_speed, 0.0, 0.0])
    pairs = (np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int64))
    step = 0

    for frame in range(1, n_frames + 1):
        for _ in range(substeps):
            t = step * dt
            F = np.zeros_like(X)

            # Aerodynamics on each grid cell
            diag1 = X[1:, 1:] - X[:-1, :-1]
            diag2 = X[1:, :-1] - X[:-1, 1:]
            area_vec = 0.5 * _cross(diag1, diag2)
            area = np.maximum(np.sqrt(_dot(area_vec, area_vec)), 1e-12)
            normal = area_vec / area[..., None]
            centre = 0.25 * (X[1:, 1:] + X[:-1, :-1] + X[1:, :-1] + X[:-1, 1:])
            v_cell = 0.25 * (V[1:, 1:] + V[:-1, :-1] + V[1:, :-1] + V[:-1, 1:])
            rel = wind - v_cell
            if wind_speed != 0.0:
                moving = centre - wind * t
                for k, amp, phase in turb:
                    rel += np.sin(moving @ k + phase)[..., None] * amp
            speed = np.sqrt(_dot(rel, rel))
            vn = _dot(rel, normal)
            pref = 0.5 * RHO_AIR * area * speed
            f_air = (pref * (CN - CF) * vn)[..., None] * normal + (pref * CF)[..., None] * rel
            f_air *= 0.25
            F[:-1, :-1] += f_air
            F[1:, :-1] += f_air
            F[:-1, 1:] += f_air
            F[1:, 1:] += f_air

            # Bending resistance along warp and weft
            f = bend_k * (X[2:] - 2 * X[1:-1] + X[:-2]) + BEND_DAMP * (V[2:] - 2 * V[1:-1] + V[:-2])
            F[:-2] -= f
            F[1:-1] += 2 * f
            F[2:] -= f
            f = (bend_k * (X[:, 2:] - 2 * X[:, 1:-1] + X[:, :-2])
                 + BEND_DAMP * (V[:, 2:] - 2 * V[:, 1:-1] + V[:, :-2]))
            F[:, :-2] -= f
            F[:, 1:-1] += 2 * f
            F[:, 2:] -= f

            V += dt * F * W[..., None]
            V[1:, :, 2] -= G * dt
            V[0] = 0.0
            X_old = X.copy()
            X += dt * V

            P = X.reshape(-1, 3)  # view of X
            for a, b, wa, wb in shear:
                pa = P.take(a, axis=0)
                pb = P.take(b, axis=0)
                d = pb - pa
                r = np.maximum(np.sqrt(_dot(d, d)), 1e-9)
                corr = d * ((r - shear_rest) / (r * (wa + wb + shear_alpha)))[:, None]
                P[a] = pa + wa[:, None] * corr
                P[b] = pb - wb[:, None] * corr

            if step % 4 == 0:
                pairs = _find_pairs(P)
            _collide(P, P_flat_w, *pairs)

            # Inextensibility goes last so that it takes priority
            for _it in range(2):
                _solve_chains(X[1:].transpose(1, 0, 2), W[1:].T)  # weft (rows)
                _solve_chains(X, W)                               # warp (columns)

            V = (X - X_old) / dt
            step += 1

        if not np.isfinite(X).all():
            raise FloatingPointError(f"simulation became unstable at frame {frame}")
        out[frame] = X

    return out
