import numpy as np

# ----------------------------------------------------------------------------
# Scarf / cloth simulation (XPBD + quadratic-drag wind), numpy only.
# ----------------------------------------------------------------------------

ROWS = 144
COLS = 52
SPACING = 0.01                 # m
TOTAL_MASS = 0.15              # kg
GRAVITY = np.array([0.0, 0.0, -9.81])
AIR_DENSITY = 1.2              # kg/m^3
DRAG_COEFF = 1.0               # normal-flow drag coefficient of the cloth
INTERNAL_DAMPING = 0.5         # 1/s, fabric internal friction
STRETCH_COMPLIANCE = 0.0       # m/N, wool barely stretches -> hard constraint
SHEAR_COMPLIANCE = 1e-4        # m/N
BEND_COMPLIANCE = 2e-2         # m/N, soft: gives drape without limpness
ITERATIONS = 10                # constraint sweeps per sub-step
TARGET_DT = 1.0 / 300.0        # maximum internal time step (s)


def _rest_positions():
    """Initial hanging scarf: x = 0, y = 0.01*j, z = -0.01*i. Shape (ROWS, COLS, 3)."""
    X = np.zeros((ROWS, COLS, 3))
    i = np.arange(ROWS)
    j = np.arange(COLS)
    X[:, :, 1] = SPACING * j[None, :]
    X[:, :, 2] = -SPACING * i[:, None]
    return X


def _build_constraints():
    """Return flat arrays (a, b, rest_length, compliance) for all distance constraints."""
    idx = np.arange(ROWS * COLS).reshape(ROWS, COLS)
    s = SPACING
    parts = []

    def add(p, q, rest, comp):
        p = p.ravel()
        q = q.ravel()
        parts.append((p, q, np.full(p.size, rest), np.full(p.size, comp)))

    # Structural (stretch): horizontal and vertical neighbours.
    add(idx[:, :-1], idx[:, 1:], s, STRETCH_COMPLIANCE)
    add(idx[:-1, :], idx[1:, :], s, STRETCH_COMPLIANCE)
    # Shear: both diagonals.
    add(idx[:-1, :-1], idx[1:, 1:], s * np.sqrt(2.0), SHEAR_COMPLIANCE)
    add(idx[:-1, 1:], idx[1:, :-1], s * np.sqrt(2.0), SHEAR_COMPLIANCE)
    # Bending: distance-2 straight-line pairs (resist folding).
    add(idx[:, :-2], idx[:, 2:], 2.0 * s, BEND_COMPLIANCE)
    add(idx[:-2, :], idx[2:, :], 2.0 * s, BEND_COMPLIANCE)

    a = np.concatenate([p[0] for p in parts])
    b = np.concatenate([p[1] for p in parts])
    rest = np.concatenate([p[2] for p in parts])
    comp = np.concatenate([p[3] for p in parts])

    # Drop constraints whose two ends are both pinned (they can never move and
    # would give a zero denominator). Pinned vertices are row 0 = indices < COLS.
    keep = ~((a < COLS) & (b < COLS))
    return a[keep], b[keep], rest[keep], comp[keep]


def _build_triangles():
    """Two triangles per grid cell, consistently oriented. Shape (T, 3)."""
    idx = np.arange(ROWS * COLS).reshape(ROWS, COLS)
    p00 = idx[:-1, :-1].ravel()
    p01 = idx[:-1, 1:].ravel()
    p10 = idx[1:, :-1].ravel()
    p11 = idx[1:, 1:].ravel()
    t1 = np.stack([p00, p10, p01], axis=1)
    t2 = np.stack([p10, p11, p01], axis=1)
    return np.concatenate([t1, t2], axis=0)


def _greedy_edge_colour(a, b, n):
    """Colour constraints so that no vertex appears twice in one colour class."""
    used = [0] * n
    color = np.empty(len(a), dtype=np.int64)
    al = a.tolist()
    bl = b.tolist()
    for k in range(len(al)):
        ia = al[k]
        ib = bl[k]
        ma = used[ia]
        mb = used[ib]
        m = ma | mb
        c = ((m + 1) & ~m).bit_length() - 1   # lowest free colour
        bit = 1 << c
        used[ia] = ma | bit
        used[ib] = mb | bit
        color[k] = c
    return color


class _Cloth:
    def __init__(self):
        self.rest = _rest_positions().reshape(-1, 3)
        self.N = self.rest.shape[0]

        self.pinned = np.zeros(self.N, dtype=bool)
        self.pinned[:COLS] = True
        self.free = ~self.pinned

        mass_each = TOTAL_MASS / self.N
        self.invm = np.where(self.pinned, 0.0, 1.0 / mass_each)

        self.tris = _build_triangles()
        self.T0 = self.tris[:, 0]
        self.T1 = self.tris[:, 1]
        self.T2 = self.tris[:, 2]
        self.tris_flat = self.tris.ravel()

        a, b, rest, comp = _build_constraints()
        color = _greedy_edge_colour(a, b, self.N)
        self.groups = []
        for c in np.unique(color):
            sel = np.nonzero(color == c)[0]
            ga = a[sel]
            gb = b[sel]
            wa = self.invm[ga]
            wb = self.invm[gb]
            self.groups.append({
                "a": ga, "b": gb,
                "rest": rest[sel], "comp": comp[sel],
                "wa": wa, "wb": wb, "wsum": wa + wb,
            })

    def aero_force(self, X, V, wind):
        """Per-vertex aerodynamic force (N) from a uniform wind vector."""
        xa, xb, xc = X[self.T0], X[self.T1], X[self.T2]
        vavg = (V[self.T0] + V[self.T1] + V[self.T2]) / 3.0

        nvec = np.cross(xb - xa, xc - xa)            # length = 2 * area
        area2 = np.linalg.norm(nvec, axis=1)
        nh = nvec / np.maximum(area2, 1e-18)[:, None]
        area = 0.5 * area2

        vrel = wind[None, :] - vavg
        vn = np.einsum("ij,ij->i", vrel, nh)         # signed normal relative speed
        fmag = 0.5 * AIR_DENSITY * DRAG_COEFF * area * vn * np.abs(vn)
        fper = (fmag / 3.0)[:, None] * nh            # each corner gets a third

        contrib = np.repeat(fper, 3, axis=0)
        F = np.empty((self.N, 3))
        for k in range(3):
            F[:, k] = np.bincount(self.tris_flat, weights=contrib[:, k], minlength=self.N)
        return F

    def step(self, X, V, dt, wind):
        # 1. External forces -> velocity (semi-implicit).
        F = self.aero_force(X, V, wind)
        V = V + dt * (F * self.invm[:, None] + GRAVITY[None, :] * self.free[:, None])
        V = V / (1.0 + INTERNAL_DAMPING * dt)
        V[self.pinned] = 0.0

        # 2. Predict positions.
        P = X + dt * V

        # 3. Constraint projection (XPBD, coloured Gauss-Seidel).
        lams = [np.zeros(len(g["a"])) for g in self.groups]
        atil = [g["comp"] / (dt * dt) for g in self.groups]
        for _ in range(ITERATIONS):
            for k, g in enumerate(self.groups):
                ga = g["a"]
                gb = g["b"]
                d = P[ga] - P[gb]
                L = np.sqrt(np.einsum("ij,ij->i", d, d))
                L = np.maximum(L, 1e-12)
                C = L - g["rest"]
                n = d / L[:, None]
                at = atil[k]
                dl = (-C - at * lams[k]) / (g["wsum"] + at)
                lams[k] = lams[k] + dl
                corr = dl[:, None] * n
                P[ga] += g["wa"][:, None] * corr
                P[gb] -= g["wb"][:, None] * corr

        # 4. Pinned vertices stay exactly put; derive velocities from positions.
        P[self.pinned] = self.rest[self.pinned]
        V = (P - X) / dt
        V[self.pinned] = 0.0
        return P, V


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres, one frame every 1/fps s;
    frame 0 is the initial state. Use any internal time step you like."""
    n_frames = int(duration * fps) + 1
    sub = max(1, int(np.ceil(1.0 / (fps * TARGET_DT) - 1e-9)))
    dt = 1.0 / (fps * sub)

    cloth = _Cloth()
    wind = np.array([float(wind_speed), 0.0, 0.0])

    X = cloth.rest.copy()
    V = np.zeros_like(X)

    out = np.empty((n_frames, ROWS, COLS, 3))
    out[0] = X.reshape(ROWS, COLS, 3)

    for f in range(1, n_frames):
        for _ in range(sub):
            X, V = cloth.step(X, V, dt, wind)
        out[f] = X.reshape(ROWS, COLS, 3)

    return out
