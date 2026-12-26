import math
import numpy as np

ROWS, COLS = 144, 52
H = 0.01                      # grid spacing [m]
MASS = 0.15                   # total mass [kg]
M = MASS / (ROWS * COLS)      # mass per point [kg]
G = 9.81

K_STRETCH = 1000.0            # thread stiffness [N/m]
K_SHEAR = 40.0                # diagonal stiffness [N/m] (cloth shears easily)
BEND = 2.0e-5                 # bending rigidity [N m]
BEND_TAU = 2.0e-3             # bending damping time [s]

RHO_AIR = 1.204
C_NORMAL = 1.2                # pressure drag coefficient
C_SKIN = 0.03                 # skin friction, both sides together
TURBULENCE = 0.18             # rms gust / mean wind, per component

THICK = 0.009                 # self-contact distance between points [m]
CUTOFF = 0.015                # contact candidate search radius [m]
K_CONTACT = 8.0               # [N/m]
C_CONTACT = 0.004             # [N s/m]
MU = 0.4                      # cloth-cloth friction

INNER = 4                     # spring steps per aero/bending/contact update
SLOW = 4                      # those updates per gust/contact-search update


class _Gusts:
    """Divergence-free frozen turbulence carried along +x by the mean wind."""

    def __init__(self, wind, modes=16, seed=7):
        rng = np.random.default_rng(seed)
        self.wind = wind
        lam = np.geomspace(0.3, 3.0, modes)
        d = rng.normal(size=(modes, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        self.k = d * (2.0 * np.pi / lam)[:, None]
        a = np.cross(d, rng.normal(size=(modes, 3)))
        a /= np.linalg.norm(a, axis=1, keepdims=True)
        a *= (lam ** (1.0 / 3.0))[:, None]
        # sum(|a|^2)/2 = 3 sigma^2
        a *= math.sqrt(6.0 / np.sum(a * a)) * TURBULENCE * abs(wind)
        self.a = a
        self.phase = rng.uniform(0.0, 2.0 * np.pi, modes)

    def __call__(self, centers, t):
        """centers: (3, r, c) -> wind velocity (3, r, c)."""
        shape = centers.shape
        if self.wind == 0.0:
            return np.zeros(shape)
        p = centers.reshape(3, -1).T
        ph = p @ self.k.T
        ph += self.phase - self.k[:, 0] * self.wind * t
        u = (np.sin(ph) @ self.a).T.reshape(shape).copy()
        u[0] += self.wind
        return u


def _dot(a, b):
    return np.einsum('kij,kij->ij', a, b)


def _cell_centers(X):
    return 0.25 * (X[:, :-1, :-1] + X[:, 1:, :-1]
                   + X[:, :-1, 1:] + X[:, 1:, 1:])


def _add_aero(F, X, V, U):
    """Pressure drag along each cell's normal plus tangential skin friction."""
    d1 = X[:, 1:, 1:] - X[:, :-1, :-1]
    d2 = X[:, :-1, 1:] - X[:, 1:, :-1]
    n = np.empty_like(d1)
    n[0] = d1[1] * d2[2] - d1[2] * d2[1]
    n[1] = d1[2] * d2[0] - d1[0] * d2[2]
    n[2] = d1[0] * d2[1] - d1[1] * d2[0]
    n *= 0.5
    area = np.sqrt(_dot(n, n)) + 1e-16
    n /= area
    vr = U - _cell_centers(V)
    vn = _dot(vr, n)
    vt = vr - vn * n
    st = np.sqrt(_dot(vt, vt))
    q = (0.25 * 0.5 * RHO_AIR) * area      # quarter of the force per corner
    f = (q * C_NORMAL * np.abs(vn) * vn) * n
    f += (q * C_SKIN * st) * vt
    F[:, :-1, :-1] += f
    F[:, 1:, :-1] += f
    F[:, :-1, 1:] += f
    F[:, 1:, 1:] += f


def _add_bending(F, X, V):
    """Gradient of 1/2 B kappa^2 in both thread directions, with damping."""
    kb = BEND / (H * H)
    Q = X + BEND_TAU * V
    b = Q[:, 2:] - 2.0 * Q[:, 1:-1] + Q[:, :-2]
    b *= kb
    F[:, 2:] -= b
    F[:, :-2] -= b
    b *= 2.0
    F[:, 1:-1] += b
    b = Q[:, :, 2:] - 2.0 * Q[:, :, 1:-1] + Q[:, :, :-2]
    b *= kb
    F[:, :, 2:] -= b
    F[:, :, :-2] -= b
    b *= 2.0
    F[:, :, 1:-1] += b


def _clearly_unfolded(X):
    """Sufficient test that the sheet cannot be touching itself."""
    e = X[:, -1].mean(axis=1) - X[:, 0].mean(axis=1)
    e[1] = 0.0
    length = math.sqrt(float(e @ e))
    if length < 1e-6:
        return False
    e /= length
    s = X[0] * e[0] + X[2] * e[2]
    y = X[1]
    a = np.diff(s, axis=0).min()
    b = np.diff(y, axis=1).min()
    c = np.abs(np.diff(y, axis=0)).max() + np.abs(np.diff(s, axis=1)).max()
    return min(a, b) - 0.5 * c > 0.5 * H


_OFFSETS = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1)
            for k in (-1, 0, 1) if (i, j, k) > (0, 0, 0)]


def _find_pairs(X):
    """Non-neighbouring point pairs closer than CUTOFF (spatial hashing)."""
    if _clearly_unfolded(X):
        return None
    P = X.reshape(3, -1)
    n = P.shape[1]
    S = 1 << 20
    c = np.floor(P / CUTOFF).astype(np.int64)
    c -= c.min(axis=1, keepdims=True) - 1
    key = (c[0] * S + c[1]) * S + c[2]
    order = np.argsort(key, kind='stable')
    sk = key[order]
    idx = np.arange(n)
    los = [idx + 1]
    his = [np.searchsorted(sk, sk, side='right')]
    for (i, j, k) in _OFFSETS:
        target = sk + (i * S + j) * S + k
        los.append(np.searchsorted(sk, target, side='left'))
        his.append(np.searchsorted(sk, target, side='right'))
    lo = np.concatenate(los)
    cnt = np.concatenate(his) - lo
    first = np.tile(idx, len(los))
    keep = cnt > 0
    lo, cnt, first = lo[keep], cnt[keep], first[keep]
    if cnt.size == 0:
        return None
    total = int(cnt.sum())
    start = np.cumsum(cnt) - cnt
    second = np.arange(total) + np.repeat(lo - start, cnt)
    a = order[np.repeat(first, cnt)]
    b = order[second]
    far = ((np.abs(a // COLS - b // COLS) > 1)
           | (np.abs(a % COLS - b % COLS) > 1))
    a, b = a[far], b[far]
    d = P[:, b] - P[:, a]
    near = np.einsum('ij,ij->j', d, d) < CUTOFF * CUTOFF
    a, b = a[near], b[near]
    return (a, b) if a.size else None


def _add_contacts(F, X, V, pairs):
    """Damped, frictional repulsion between touching parts of the scarf."""
    a, b = pairs
    P = X.reshape(3, -1)
    W = V.reshape(3, -1)
    d = P[:, b] - P[:, a]
    r = np.sqrt(np.einsum('ij,ij->j', d, d))
    hit = r < THICK
    if not hit.any():
        return
    a, b, d = a[hit], b[hit], d[:, hit]
    r = np.maximum(r[hit], 1e-9)
    n = d / r
    dv = W[:, b] - W[:, a]
    vn = np.einsum('ij,ij->j', dv, n)
    fn = np.maximum(K_CONTACT * (THICK - r) - C_CONTACT * vn, 0.0)
    vt = dv - vn * n
    st = np.sqrt(np.einsum('ij,ij->j', vt, vt)) + 1e-12
    f = fn * n - (np.minimum(MU * fn, C_CONTACT * st) / st) * vt
    size = P.shape[1]
    for k in range(3):
        net = (np.bincount(b, weights=f[k], minlength=size)
               - np.bincount(a, weights=f[k], minlength=size))
        F[k] += net.reshape(ROWS, COLS)


def simulate(duration: float = 4.0, wind_speed: float = 5.0,
             fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres,
    one frame every 1/fps s; frame 0 is the initial state."""
    n_frames = int(duration * fps) + 1
    wind = float(wind_speed)

    X = np.zeros((3, ROWS, COLS))
    X[1] = H * np.arange(COLS)[None, :]
    X[2] = -H * np.arange(ROWS)[:, None]
    V = np.zeros_like(X)
    pinned = X[:, 0].copy()

    out = np.empty((n_frames, ROWS, COLS, 3))
    out[0] = X.transpose(1, 2, 0)

    # Stiffer threads in strong wind, so that stretch stays small.
    ks = K_STRETCH * min(max((wind / 6.0) ** 2, 1.0), 4.0)

    # Explicit stability: (w dt)^2 + 2 gamma dt < 4; used here: about 2.9.
    omega = math.sqrt(4.0 * (ks + K_SHEAR) / M)
    dt_max = 1.38 / omega
    n_outer = max(1, math.ceil(1.0 / (fps * INNER * dt_max)))
    dt = 1.0 / (fps * INNER * n_outer)
    damp_stretch = 0.1 * M / dt
    damp_shear = 0.025 * M / dt

    # Rest lengths: the given hanging shape is the exact static equilibrium.
    below = (ROWS - 1 - np.arange(ROWS - 1))[:, None]
    rest_warp = H - below * (M * G / ks)
    diag = H * math.sqrt(2.0)

    A = np.zeros_like(X)         # acceleration
    full = slice(None)
    head, tail = slice(None, -1), slice(1, None)
    layout = [
        ((full, head, full), (full, tail, full), ks, damp_stretch, rest_warp),
        ((full, full, head), (full, full, tail), ks, damp_stretch, H),
        ((full, head, head), (full, tail, tail), K_SHEAR, damp_shear, diag),
        ((full, head, tail), (full, tail, head), K_SHEAR, damp_shear, diag),
    ]
    springs = []
    for sa, sb, k, c, rest in layout:
        d = X[sb] - X[sa]
        length = np.sqrt(_dot(d, d))
        kk = k / M
        cc = c / (M * dt)
        # accel = kk*(L - rest) + cc*(L - Lprev)
        #       = (kk + cc)*L - kk*rest - cc*Lprev
        springs.append([X[sa], X[sb], A[sa], A[sb], d, length,
                        np.empty_like(length), np.empty_like(length),
                        kk + cc, kk * rest, cc])

    gusts = _Gusts(wind)
    F = np.zeros_like(X)
    step = np.empty_like(X)
    U = None
    pairs = None
    count = 0

    for frame in range(1, n_frames):
        for _ in range(n_outer):
            if count % SLOW == 0:
                t = count * INNER * dt
                U = gusts(_cell_centers(X), t)
                pairs = _find_pairs(X)
            count += 1

            # Slowly varying forces, held over INNER spring steps.
            F.fill(0.0)
            _add_aero(F, X, V, U)
            _add_bending(F, X, V)
            if pairs is not None:
                _add_contacts(F, X, V, pairs)
            F /= M
            F[2] -= G

            for _ in range(INNER):
                A[...] = F
                for sp in springs:
                    xa, xb, aa, ab, d, prev, cur, s, kc, kr, cc = sp
                    np.subtract(xb, xa, out=d)
                    np.einsum('kij,kij->ij', d, d, out=cur)
                    np.sqrt(cur, out=cur)
                    np.multiply(cur, kc, out=s)
                    s -= kr
                    prev *= cc
                    s -= prev
                    s /= cur
                    d *= s
                    aa += d
                    ab -= d
                    sp[5], sp[6] = cur, prev
                # Symplectic Euler
                np.multiply(A, dt, out=step)
                V += step
                V[:, 0] = 0.0
                np.multiply(V, dt, out=step)
                X += step

        X[:, 0] = pinned
        out[frame] = X.transpose(1, 2, 0)

    return out


if __name__ == "__main__":
    pos = simulate()
    tip = pos[-1, -1].mean(axis=0) - pos[-1, 0].mean(axis=0)
    print(pos.shape, "finite:", bool(np.isfinite(pos).all()))
    print("angle from vertical [deg]:",
          math.degrees(math.atan2(tip[0], -tip[2])))
    warp = np.linalg.norm(np.diff(pos, axis=1), axis=-1)
    print("max lengthwise strain:", warp.max() / H - 1.0)
