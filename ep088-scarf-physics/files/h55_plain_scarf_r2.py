import numpy as np

# ---------------------------------------------------------------------------
# Wool scarf simulation: XPBD (extended position-based dynamics) cloth with
# structural, shear and bending constraints, per-triangle aerodynamic forces,
# gravity, air damping, and a pinned top row.
# ---------------------------------------------------------------------------

ROWS, COLS = 144, 52
N = ROWS * COLS
TOTAL_MASS = 0.15                  # kg
SPACING = 0.01                     # m
GRAVITY = np.array([0.0, 0.0, -9.81])
AIR_DENSITY = 1.2                  # kg/m^3
CN = 1.2                           # normal (pressure) drag coefficient
CT = 0.04                          # tangential (skin friction) coefficient
LINEAR_DAMPING = 0.5               # 1/s, internal/material damping

# XPBD compliances (m/N = 1/stiffness). Wool is nearly inextensible.
ALPHA = {0: 1e-6,    # stretch (structural)
         1: 1e-5,    # shear (diagonal)
         2: 1e-2}    # bending (skip-one)
N_SUB = 16           # substeps per output frame (480 Hz at 30 fps)
N_ITER = 5           # constraint iterations per substep


def _topology():
    idx = np.arange(N).reshape(ROWS, COLS)
    specs = [
        (0, idx[:, :-1], idx[:, 1:]),     # horizontal
        (0, idx[:-1, :], idx[1:, :]),     # vertical
        (1, idx[:-1, :-1], idx[1:, 1:]),  # shear \
        (1, idx[:-1, 1:], idx[1:, :-1]),  # shear /
        (2, idx[:, :-2], idx[:, 2:]),     # bend across columns
        (2, idx[:-2, :], idx[2:, :]),     # bend across rows
    ]
    A = np.concatenate([s[1].ravel() for s in specs])
    B = np.concatenate([s[2].ravel() for s in specs])
    K = np.concatenate([np.full(s[1].size, s[0], dtype=int) for s in specs])

    p00 = idx[:-1, :-1].ravel()
    p10 = idx[1:, :-1].ravel()
    p01 = idx[:-1, 1:].ravel()
    p11 = idx[1:, 1:].ravel()
    tris = np.concatenate([np.stack([p00, p10, p01], 1),
                           np.stack([p10, p11, p01], 1)])

    ci_q, cj_q = np.meshgrid(np.arange(ROWS - 1) + 0.5,
                             np.arange(COLS - 1) + 0.5, indexing="ij")
    tri_ci = np.concatenate([ci_q.ravel(), ci_q.ravel()])
    tri_cj = np.concatenate([cj_q.ravel(), cj_q.ravel()])
    return A, B, K, tris, tri_ci, tri_cj


def _color_constraints(A, B):
    """Greedy edge colouring: within one colour no two constraints share a point,
    so each colour group can be projected with vectorised fancy indexing."""
    used = [set() for _ in range(N)]
    colors = np.empty(len(A), dtype=int)
    for k in range(len(A)):
        a, b = A[k], B[k]
        forbidden = used[a] | used[b]
        c = 0
        while c in forbidden:
            c += 1
        colors[k] = c
        used[a].add(c)
        used[b].add(c)
    return colors


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres, one frame every 1/fps s;
    frame 0 is the initial state. Use any internal time step you like."""
    n_frames = int(duration * fps) + 1
    dt = 1.0 / (fps * N_SUB)

    # Initial state: hanging straight down, at rest.
    I, J = np.indices((ROWS, COLS))
    X0 = np.zeros((ROWS, COLS, 3))
    X0[..., 1] = SPACING * J
    X0[..., 2] = -SPACING * I
    X0 = X0.reshape(N, 3)

    A, B, K, tris, tri_ci, tri_cj = _topology()
    rest = np.linalg.norm(X0[A] - X0[B], axis=1)

    pinned = np.zeros(N, dtype=bool)
    pinned[:COLS] = True                       # row 0 tied to the pole
    m_point = TOTAL_MASS / N
    invm = np.full(N, 1.0 / m_point)
    invm[pinned] = 0.0

    alpha_arr = np.array([ALPHA[0], ALPHA[1], ALPHA[2]])

    # Constraint groups (colours) with precomputed data.
    colors = _color_constraints(A, B)
    groups = []
    for c in range(colors.max() + 1):
        sel = np.nonzero(colors == c)[0]
        gA, gB = A[sel], B[sel]
        gwA, gwB = invm[gA], invm[gB]
        groups.append(dict(
            A=gA, B=gB, L=rest[sel],
            alpha=alpha_arr[K[sel]],
            wA=gwA, wB=gwB, wsum=gwA + gwB,
        ))

    tris_flat = tris.ravel()
    tri_ci_rep = tri_ci
    tri_cj_rep = tri_cj

    def aero_forces(X, V, t):
        P = X[tris]                                  # (T,3,3)
        Vt = V[tris].mean(axis=1)                    # (T,3)
        nvec = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        area2 = np.linalg.norm(nvec, axis=1)
        nhat = nvec / (area2[:, None] + 1e-18)
        area = 0.5 * area2

        # Gusty wind with a smooth spatial/temporal variation.
        gust = (1.0
                + 0.20 * np.sin(2 * np.pi * 0.5 * t + 0.15 * tri_cj_rep)
                + 0.10 * np.sin(2 * np.pi * 1.3 * t + 0.30 * tri_ci_rep))
        U = wind_speed * gust
        vrel = np.zeros_like(Vt)
        vrel[:, 0] = U
        vrel -= Vt

        vn = np.einsum("ij,ij->i", vrel, nhat)
        vt = vrel - vn[:, None] * nhat
        vt_mag = np.linalg.norm(vt, axis=1)

        q = 0.5 * AIR_DENSITY * area[:, None]
        F = q * (CN * np.abs(vn)[:, None] * vn[:, None] * nhat
                 + CT * vt_mag[:, None] * vt)
        return F

    X = X0.copy()
    V = np.zeros((N, 3))
    frames = np.empty((n_frames, ROWS, COLS, 3))
    frames[0] = X0.reshape(ROWS, COLS, 3)

    for f in range(1, n_frames):
        for s in range(N_SUB):
            step = (f - 1) * N_SUB + s
            t = step * dt

            # External forces: aerodynamics distributed to vertices.
            F = aero_forces(X, V, t)
            contrib = np.repeat(F / 3.0, 3, axis=0)
            Fp = np.empty((N, 3))
            for c in range(3):
                Fp[:, c] = np.bincount(tris_flat, weights=contrib[:, c], minlength=N)

            # Explicit velocity update (gravity + aero) and damping.
            V += dt * (GRAVITY + Fp * invm[:, None])
            V *= np.exp(-LINEAR_DAMPING * dt)
            V[pinned] = 0.0

            # Predict positions.
            Xn = X + dt * V

            # XPBD constraint projection.
            lams = [np.zeros(len(g["A"])) for g in groups]
            for _ in range(N_ITER):
                for gi, g in enumerate(groups):
                    gA, gB = g["A"], g["B"]
                    d = Xn[gA] - Xn[gB]
                    l = np.sqrt(np.einsum("ij,ij->i", d, d)) + 1e-12
                    C = l - g["L"]
                    at = g["alpha"] / (dt * dt)
                    dl = (-C - at * lams[gi]) / (g["wsum"] + at)
                    lams[gi] += dl
                    corr = (dl / l)[:, None] * d
                    Xn[gA] += g["wA"][:, None] * corr
                    Xn[gB] -= g["wB"][:, None] * corr

            # Update velocities from position change; keep pinned row fixed.
            V = (Xn - X) / dt
            X = Xn
            X[pinned] = X0[pinned]
            V[pinned] = 0.0

        frames[f] = X.reshape(ROWS, COLS, 3)

    return frames
