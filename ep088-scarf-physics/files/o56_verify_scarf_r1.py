import math
import numpy as np

R, C = 144, 52              # rows, columns
H0 = 0.01                   # grid spacing [m]
MASS = 0.15                 # total mass [kg]
G = 9.81
M = MASS / (R * C)          # mass per point [kg]
AREA = (R - 1) * (C - 1) * H0 * H0 / (R * C)   # cloth area per point [m^2]

# Fabric (membrane stiffness in N/m, i.e. tension per width per unit strain)
K_WARP = 3000.0             # along the length
K_WEFT = 2000.0             # across the width
K_SHEAR = 60.0              # woven cloth shears easily
BEND = 4.0e-5               # bending rigidity [N m]
KB = BEND / H0 ** 2
BEND_TAU = 3.0e-3           # bending damping time [s]

# Air
RHO = 1.225
CN_CROSS = 1.2              # flat plate, broadside
CN_LIFT = 0.5               # slender plate at small incidence
C_FRICTION = 0.02           # skin friction, both sides together
TURBULENCE = 0.12           # rms gust per axis / mean wind speed

# Time stepping
MACRO_DT = 4.0e-4           # air, damping, contact
SUBSTEPS = 8                # elastic steps per macro step (dt <= 5e-5 s)

# Self-contact
R_CONTACT = 0.012
R_LIST = 0.022
K_CONTACT = 8.0             # [N/m]
C_CONTACT = 2.0e-3          # [N s/m]


class _Elastic:
    """Stretch, shear and bending forces; all internal forces sum to zero."""

    def __init__(self):
        self.dw = np.empty((3, R - 1, C))
        self.tw = np.empty_like(self.dw)
        self.lw = np.empty((3, R - 2, C))
        self.df = np.empty((3, R, C - 1))
        self.tf = np.empty_like(self.df)
        self.lf = np.empty((3, R, C - 2))
        self.ds = np.empty((3, R - 1, C - 1))
        self.qs = np.empty_like(self.ds)

    @staticmethod
    def _tension(d, t, rest2, k):
        # Green-strain spring: t = k (l^2 - L^2) / (2 L^2) * d
        np.multiply(d, d, out=t)
        s = t[0] + t[1]
        s += t[2]
        s -= rest2
        s *= k / (2.0 * rest2)
        np.multiply(d, s, out=t)

    def add(self, X, F):
        h2 = H0 * H0
        # lengthwise stretch + bending
        d, t, b = self.dw, self.tw, self.lw
        np.subtract(X[:, 1:], X[:, :-1], out=d)
        self._tension(d, t, h2, K_WARP)
        np.subtract(d[:, 1:], d[:, :-1], out=b)
        b *= KB
        t[:, 1:] += b
        t[:, :-1] -= b
        F[:, :-1] += t
        F[:, 1:] -= t
        # crosswise stretch + bending
        d, t, b = self.df, self.tf, self.lf
        np.subtract(X[:, :, 1:], X[:, :, :-1], out=d)
        self._tension(d, t, h2, K_WEFT)
        np.subtract(d[:, :, 1:], d[:, :, :-1], out=b)
        b *= KB
        t[:, :, 1:] += b
        t[:, :, :-1] -= b
        F[:, :, :-1] += t
        F[:, :, 1:] -= t
        # shear (both diagonals)
        d, t = self.ds, self.qs
        np.subtract(X[:, 1:, 1:], X[:, :-1, :-1], out=d)
        self._tension(d, t, 2.0 * h2, K_SHEAR)
        F[:, :-1, :-1] += t
        F[:, 1:, 1:] -= t
        np.subtract(X[:, 1:, :-1], X[:, :-1, 1:], out=d)
        self._tension(d, t, 2.0 * h2, K_SHEAR)
        F[:, :-1, 1:] += t
        F[:, 1:, :-1] -= t


def _damp(X, V, dt):
    """Internal fabric damping as dissipative velocity impulses."""
    # Stretch-rate damping, acting only along the threads
    c = 0.15 / (H0 * H0)    # (coefficient * dt / M) / h^2; stable below 0.25
    dw = X[:, 1:] - X[:, :-1]
    tw = dw * (((V[:, 1:] - V[:, :-1]) * dw).sum(axis=0) * c)
    df = X[:, :, 1:] - X[:, :, :-1]
    tf = df * (((V[:, :, 1:] - V[:, :, :-1]) * df).sum(axis=0) * c)
    V[:, :-1] += tw
    V[:, 1:] -= tw
    V[:, :, :-1] += tf
    V[:, :, 1:] -= tf
    V[:, 0] = 0.0
    # Curvature-rate damping (zero for any rigid motion)
    cb = min(KB * BEND_TAU * dt / M, 0.03)
    lw = (V[:, 2:] - 2.0 * V[:, 1:-1] + V[:, :-2]) * cb
    lf = (V[:, :, 2:] - 2.0 * V[:, :, 1:-1] + V[:, :, :-2]) * cb
    V[:, 1:-1] += 2.0 * lw
    V[:, 2:] -= lw
    V[:, :-2] -= lw
    V[:, :, 1:-1] += 2.0 * lf
    V[:, :, 2:] -= lf
    V[:, :, :-2] -= lf
    V[:, 0] = 0.0


class _Wind:
    """Mean wind along +x plus zero-mean, divergence-free eddies carried by it."""

    def __init__(self, speed):
        self.speed = float(speed)
        rng = np.random.default_rng(7)
        n = 12
        lam = np.geomspace(0.3, 3.0, n)
        k = np.stack([np.ones(n), rng.normal(0, 0.35, n), rng.normal(0, 0.35, n)])
        k /= np.linalg.norm(k, axis=0)
        e = rng.normal(size=(3, n))
        e -= k * (e * k).sum(axis=0)
        e /= np.linalg.norm(e, axis=0)
        amp = lam ** (1.0 / 3.0)
        amp *= math.sqrt(6.0 / np.sum(amp ** 2)) * TURBULENCE * abs(self.speed)
        self.k = k * (2.0 * np.pi / lam)
        self.e = e * amp
        self.phase = rng.uniform(0, 2 * np.pi, n)

    def field(self, X, t):
        W = np.zeros_like(X)
        if self.speed != 0.0:
            arg = self.k.T @ X.reshape(3, -1)
            arg += (self.phase - self.k[0] * self.speed * t)[:, None]
            W[:] = (self.e @ np.cos(arg)).reshape(X.shape)
            W[0] += self.speed
        return W


def _air_force(X, V, W):
    """Pressure and skin friction from the air velocity relative to the cloth."""
    a = np.empty_like(X)
    a[:, 1:-1] = X[:, 2:] - X[:, :-2]
    a[:, 0] = X[:, 1] - X[:, 0]
    a[:, -1] = X[:, -1] - X[:, -2]
    b = np.empty_like(X)
    b[:, :, 1:-1] = X[:, :, 2:] - X[:, :, :-2]
    b[:, :, 0] = X[:, :, 1] - X[:, :, 0]
    b[:, :, -1] = X[:, :, -1] - X[:, :, -2]
    n = np.empty_like(X)
    n[0] = a[1] * b[2] - a[2] * b[1]
    n[1] = a[2] * b[0] - a[0] * b[2]
    n[2] = a[0] * b[1] - a[1] * b[0]
    n /= np.sqrt((n * n).sum(axis=0)) + 1e-12

    rel = W - V
    vn = (rel * n).sum(axis=0)
    vt = rel - vn * n
    st = np.sqrt((vt * vt).sum(axis=0))
    q = 0.5 * RHO * AREA
    return (n * (q * vn * (CN_LIFT * st + CN_CROSS * np.abs(vn)))
            + vt * (q * C_FRICTION * st))


class _SelfContact:
    """Point-point repulsion between separate parts of the scarf.

    4x4-point patches give a cheap broad phase; touching patches are skipped.
    """

    def __init__(self):
        pr, pc = R // 4, C // 4
        self.pr, self.pc = pr, pc
        ids = np.arange(R * C).reshape(pr, 4, pc, 4)
        self.ids = ids.transpose(0, 2, 1, 3).reshape(pr * pc, 16)
        r, c = np.divmod(np.arange(pr * pc), pc)
        far = np.maximum(np.abs(r[:, None] - r), np.abs(c[:, None] - c)) >= 2
        self.mask = np.triu(far, 1)
        self.reach2 = (2 * 1.5 * math.sqrt(2.0) * H0 * 1.03 + R_LIST) ** 2
        self.i = self.j = np.empty(0, dtype=np.int64)

    def rebuild(self, X):
        c = X.reshape(3, self.pr, 4, self.pc, 4).mean(axis=(2, 4)).reshape(3, -1)
        sq = (c * c).sum(axis=0)
        d2 = sq[:, None] + sq - 2.0 * (c.T @ c)
        p, q = np.nonzero((d2 < self.reach2) & self.mask)
        if p.size == 0:
            self.i = self.j = np.empty(0, dtype=np.int64)
            return
        shape = (p.size, 16, 16)
        i = np.broadcast_to(self.ids[p][:, :, None], shape).ravel()
        j = np.broadcast_to(self.ids[q][:, None, :], shape).ravel()
        x = X.reshape(3, -1)
        d = x[:, i] - x[:, j]
        near = (d * d).sum(axis=0) < R_LIST ** 2
        self.i, self.j = i[near], j[near]

    def add(self, X, V, F):
        if self.i.size == 0:
            return
        x, v = X.reshape(3, -1), V.reshape(3, -1)
        d = x[:, self.i] - x[:, self.j]
        r2 = (d * d).sum(axis=0)
        hit = r2 < R_CONTACT ** 2
        if not hit.any():
            return
        i, j = self.i[hit], self.j[hit]
        d = d[:, hit]
        r = np.sqrt(r2[hit]) + 1e-9
        f = d * (K_CONTACT * (R_CONTACT - r) / r)
        f -= C_CONTACT * (v[:, i] - v[:, j])
        n = R * C
        for k in range(3):
            F[k] += (np.bincount(i, f[k], n) - np.bincount(j, f[k], n)).reshape(R, C)


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres,
    one frame every 1/fps s; frame 0 is the initial state."""
    n_frames = int(duration * fps) + 1
    X = np.zeros((3, R, C))
    X[1] = H0 * np.arange(C)[None, :]
    X[2] = -H0 * np.arange(R)[:, None]
    V = np.zeros_like(X)
    F = np.empty_like(X)
    step = np.empty_like(X)

    out = np.empty((n_frames, R, C, 3))
    out[0] = X.transpose(1, 2, 0)

    n_macro = max(1, math.ceil(1.0 / fps / MACRO_DT))
    big_dt = 1.0 / fps / n_macro
    dt = big_dt / SUBSTEPS

    elastic = _Elastic()
    wind = _Wind(wind_speed)
    contact = _SelfContact()
    W = None
    count = 0

    for frame in range(1, n_frames):
        for _ in range(n_macro):
            if count % 4 == 0:
                W = wind.field(X, count * big_dt)
            if count % 6 == 0:
                contact.rebuild(X)

            # Slow forces and damping, applied as impulses
            ext = _air_force(X, V, W)
            contact.add(X, V, ext)
            ext *= big_dt / M
            V += ext
            V[:, 0] = 0.0
            _damp(X, V, big_dt)

            # Gravity and stiff elasticity: symplectic Euler
            for _ in range(SUBSTEPS):
                F.fill(0.0)
                elastic.add(X, F)
                F *= dt / M
                F[2] -= G * dt
                F[:, 0] = 0.0            # row tied to the pole
                V += F
                np.multiply(V, dt, out=step)
                X += step
            count += 1

        if not np.isfinite(X).all():
            raise FloatingPointError("Cloth simulation became unstable")
        out[frame] = X.transpose(1, 2, 0)
    return out
