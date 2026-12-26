import numpy as np

ROWS, COLS, DX = 144, 52, 0.01
TOTAL_MASS = 0.15
MASS = TOTAL_MASS / (ROWS * COLS)      # kg per point
G = 9.81

# Fabric (membrane values in N/m, typical of a woven/knitted wool)
K_STRETCH, K_STRETCH_VISC, TAU_STRETCH = 1200.0, 300.0, 0.010
K_SHEAR, K_SHEAR_VISC, TAU_SHEAR = 40.0, 20.0, 0.020
C_SPRING = 0.005                       # N s/m, damps grid-scale vibration
BENDING = 4e-5                         # bending rigidity, N m
K_BEND = BENDING / DX**2
TAU_BEND = 1e-3                        # s, bending damping time

# Air
RHO_AIR = 1.2
C_NORMAL = 1.2                         # flat-plate pressure drag
C_FRICTION = 0.04                      # skin friction, both sides together
TURBULENCE = 0.12                      # rms gust per axis / mean wind speed

# Self-contact
CONTACT_DIST = 0.009
CONTACT_MARGIN = 0.010
K_CONTACT = 60.0
C_CONTACT = 0.002

H_MAX = 9e-5                           # s, below the explicit stability limit
SLOW_EVERY = 4                         # steps between air/bending updates
SEARCH_EVERY = 16                      # steps between contact/gust updates


class _Springs:
    """Family of viscoelastic springs joining X[a] to X[b]."""

    def __init__(self, X, a, b, k, k_visc, tau, h):
        self.a, self.b = a, b
        self.D = X[b] - X[a]
        self.T = np.empty_like(self.D)
        self.L = np.sqrt((self.D**2).sum(axis=0))
        self.L_prev = self.L.copy()
        self.rest = float(self.L.mean())
        self.q = np.zeros_like(self.L)     # relaxed extension (Maxwell branch)
        self.e = np.empty_like(self.L)
        self.s = np.empty_like(self.L)
        self.w = np.empty_like(self.L)
        self.k_total, self.k_visc = k + k_visc, k_visc
        self.relax = h / tau
        self.c_h = C_SPRING / h

    def add_force(self, X, F):
        D, T, e, s, w = self.D, self.T, self.e, self.s, self.w
        self.L, self.L_prev = self.L_prev, self.L
        L = self.L
        np.subtract(X[self.b], X[self.a], out=D)
        np.multiply(D, D, out=T)
        np.add(T[0], T[1], out=L)
        L += T[2]
        np.sqrt(L, out=L)
        np.subtract(L, self.rest, out=e)
        np.multiply(e, self.k_total, out=s)
        np.multiply(self.q, self.k_visc, out=w)
        s -= w
        np.subtract(L, self.L_prev, out=w)   # = h * extension rate
        w *= self.c_h
        s += w
        s /= L
        D *= s
        F[self.a] += D
        F[self.b] -= D
        e -= self.q
        e *= self.relax
        self.q += e


class _Wind:
    """Mean wind along +x plus zero-mean, divergence-free gusts carried by it."""

    def __init__(self, speed, seed=7, modes=16):
        rng = np.random.default_rng(seed)
        self.speed = speed
        lam = np.geomspace(0.2, 2.0, modes)
        cos_t = rng.uniform(0.4, 1.0, modes)
        sin_t = np.sqrt(1.0 - cos_t**2)
        az = rng.uniform(0.0, 2 * np.pi, modes)
        unit = np.stack([cos_t, sin_t * np.cos(az), sin_t * np.sin(az)], axis=1)
        self.k = unit * (2 * np.pi / lam)[:, None]
        amp = np.cross(unit, rng.normal(size=(modes, 3)))
        amp /= np.linalg.norm(amp, axis=1, keepdims=True)
        amp *= (lam ** (1.0 / 3.0))[:, None]
        rms = np.sqrt(0.5 * (amp**2).sum())
        self.amp = amp * (np.sqrt(3.0) * TURBULENCE * abs(speed) / rms)
        self.phase = rng.uniform(0.0, 2 * np.pi, modes)

    def sample(self, P, t):
        W = np.zeros_like(P)
        if self.speed != 0.0:
            arg = P.reshape(3, -1).T @ self.k.T
            arg += self.phase - self.k[:, 0] * (self.speed * t)
            W[...] = (np.cos(arg) @ self.amp).T.reshape(P.shape)
            W[0] += self.speed
        return W


def _add_air_force(X, V, W, F):
    """Quadratic normal pressure and tangential friction on every cell."""
    d1 = X[:, 1:, 1:] - X[:, :-1, :-1]
    d2 = X[:, 1:, :-1] - X[:, :-1, 1:]
    A = np.empty_like(d1)                    # area vector
    A[0] = d1[1] * d2[2] - d1[2] * d2[1]
    A[1] = d1[2] * d2[0] - d1[0] * d2[2]
    A[2] = d1[0] * d2[1] - d1[1] * d2[0]
    A *= 0.5
    row_sum = V[:, 1:] + V[:, :-1]
    U = W - 0.25 * (row_sum[:, :, 1:] + row_sum[:, :, :-1])
    A2 = A[0]**2 + A[1]**2 + A[2]**2 + 1e-16
    UA = U[0] * A[0] + U[1] * A[1] + U[2] * A[2]
    speed = np.sqrt(U[0]**2 + U[1]**2 + U[2]**2)
    ct = (0.5 * RHO_AIR * C_FRICTION) * speed * np.sqrt(A2)
    cn = ((0.5 * RHO_AIR * C_NORMAL) * np.abs(UA) - ct) * UA / A2
    f = 0.25 * (cn * A + ct * U)             # quarter to each corner
    F[:, :-1, :-1] += f
    F[:, 1:, :-1] += f
    F[:, :-1, 1:] += f
    F[:, 1:, 1:] += f


def _add_bending_force(X, V, F):
    Y = X + TAU_BEND * V
    d = Y[:, 2:] - 2.0 * Y[:, 1:-1] + Y[:, :-2]
    d *= K_BEND
    F[:, :-2] -= d
    F[:, 2:] -= d
    d *= 2.0
    F[:, 1:-1] += d
    d = Y[:, :, 2:] - 2.0 * Y[:, :, 1:-1] + Y[:, :, :-2]
    d *= K_BEND
    F[:, :, :-2] -= d
    F[:, :, 2:] -= d
    d *= 2.0
    F[:, :, 1:-1] += d


class _SelfContact:
    """Soft repulsion between layers; 4x4 blocks are used as a broad phase."""

    B = 4

    def __init__(self):
        b = self.B
        self.nr, self.nc = ROWS // b, COLS // b
        n = self.nr * self.nc
        self.ids = (np.arange(ROWS * COLS)
                    .reshape(self.nr, b, self.nc, b)
                    .transpose(0, 2, 1, 3).reshape(n, b * b))
        r, c = np.divmod(np.arange(n), self.nc)
        sep = np.maximum(np.abs(r[:, None] - r), np.abs(c[:, None] - c))
        radius = np.sqrt(2.0) * 0.5 * (b - 1) * DX
        far = 2 * radius + CONTACT_DIST + CONTACT_MARGIN
        thr2 = np.where(sep > 1, far**2, 0.03**2)
        thr2[np.tril_indices(n)] = -1.0
        self.thr2 = thr2
        self.I = self.J = np.empty(0, dtype=np.int64)

    def search(self, X):
        b = self.B
        C = X.reshape(3, self.nr, b, self.nc, b).mean(axis=(2, 4)).reshape(3, -1)
        n2 = (C**2).sum(axis=0)
        d2 = C.T @ C
        d2 *= -2.0
        d2 += n2
        d2 += n2[:, None]
        bi, bj = np.nonzero(d2 < self.thr2)
        if bi.size == 0:
            self.I = self.J = np.empty(0, dtype=np.int64)
            return
        m = b * b
        I = np.repeat(self.ids[bi], m, axis=1).ravel()
        J = np.tile(self.ids[bj], (1, m)).ravel()
        P = X.reshape(3, -1)
        d = P[:, J] - P[:, I]
        near = (d**2).sum(axis=0) < (CONTACT_DIST + CONTACT_MARGIN)**2
        I, J = I[near], J[near]
        sep = np.maximum(np.abs(I // COLS - J // COLS),
                         np.abs(I % COLS - J % COLS))
        keep = sep >= 3
        self.I, self.J = I[keep], J[keep]

    def add_force(self, X, V, F):
        if self.I.size == 0:
            return
        P, Q = X.reshape(3, -1), V.reshape(3, -1)
        d = P[:, self.J] - P[:, self.I]
        L2 = (d**2).sum(axis=0)
        hit = np.nonzero(L2 < CONTACT_DIST**2)[0]
        if hit.size == 0:
            return
        I, J, d = self.I[hit], self.J[hit], d[:, hit]
        L = np.sqrt(L2[hit]) + 1e-9
        f = d * (K_CONTACT * (CONTACT_DIST - L) / L)
        f += C_CONTACT * (Q[:, J] - Q[:, I])
        f_J = f
        # Relative-velocity term must oppose motion of J relative to I.
        f_J -= 2.0 * C_CONTACT * (Q[:, J] - Q[:, I])
        n = ROWS * COLS
        for a in range(3):
            total = (np.bincount(J, weights=f_J[a], minlength=n)
                     - np.bincount(I, weights=f_J[a], minlength=n))
            F[a] += total.reshape(ROWS, COLS)


def simulate(duration: float = 4.0, wind_speed: float = 5.0,
             fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres,
    one frame every 1/fps s; frame 0 is the initial state."""
    n_frames = int(duration * fps) + 1
    substeps = max(1, int(np.ceil(1.0 / (fps * H_MAX))))
    h = 1.0 / (fps * substeps)

    X = np.zeros((3, ROWS, COLS))
    X[1] = DX * np.arange(COLS)[None, :]
    X[2] = -DX * np.arange(ROWS)[:, None]
    V = np.zeros_like(X)
    F = np.zeros_like(X)
    F_slow = np.zeros_like(X)
    step_buf = np.empty_like(X)

    out = np.empty((n_frames, ROWS, COLS, 3))
    out[0] = X.transpose(1, 2, 0)

    s = slice(None)
    lo, hi = slice(None, -1), slice(1, None)
    stretch = (K_STRETCH, K_STRETCH_VISC, TAU_STRETCH, h)
    shear = (K_SHEAR, K_SHEAR_VISC, TAU_SHEAR, h)
    springs = [
        _Springs(X, (s, lo, s), (s, hi, s), *stretch),
        _Springs(X, (s, s, lo), (s, s, hi), *stretch),
        _Springs(X, (s, lo, lo), (s, hi, hi), *shear),
        _Springs(X, (s, lo, hi), (s, hi, lo), *shear),
    ]
    wind = _Wind(float(wind_speed))
    contact = _SelfContact()
    W = None
    step = 0

    for frame in range(1, n_frames):
        for _ in range(substeps):
            if step % SEARCH_EVERY == 0:
                contact.search(X)
                W = wind.sample(X[:, :-1, :-1], step * h)
            if step % SLOW_EVERY == 0:
                F_slow.fill(0.0)
                F_slow[2] = -MASS * G
                _add_air_force(X, V, W, F_slow)
                _add_bending_force(X, V, F_slow)

            np.copyto(F, F_slow)
            for family in springs:
                family.add_force(X, F)
            contact.add_force(X, V, F)

            # Symplectic Euler; the tied row never moves.
            F *= h / MASS
            F[:, 0] = 0.0
            V += F
            np.multiply(V, h, out=step_buf)
            X += step_buf
            step += 1
        out[frame] = X.transpose(1, 2, 0)

    return out
