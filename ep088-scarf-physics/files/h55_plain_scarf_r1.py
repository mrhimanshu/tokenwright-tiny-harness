"""
Wool scarf cloth simulation (XPBD / position-based dynamics).

Model
-----
* 144 x 52 particle grid, total mass 0.15 kg (equal particle masses).
* Structural (stretch) and shear distance constraints solved with XPBD.
  Wool barely stretches, so the stretch compliance is tiny (almost inextensible).
* Bending resistance is a soft spring between particles two apart (scarves fold easily).
* Aerodynamics: every triangle gets a pressure force along its normal, proportional to
  (v_air - v_tri . n)|...|, plus a small tangential friction drag. Forces are split
  equally among the triangle's three vertices. The wind has a mild spatio-temporal gust.
* Gravity acts along -z. The top row (row 0) is pinned and never moves.
* Integration: 8 substeps per output frame, 8 XPBD iterations per substep.
  Constraints are grouped by graph colour so every group is conflict-free and can be
  solved with vectorised numpy (Gauss-Seidel by colour).

Typical runtime for the default 4 s / 30 fps is a few seconds.
"""
import numpy as np

# ----------------------------------------------------------------------------
# Physical and numerical parameters
# ----------------------------------------------------------------------------
ROWS = 144
COLS = 52
NPTS = ROWS * COLS
SPACING = 0.01                              # m
TOTAL_MASS = 0.15                           # kg
PARTICLE_MASS = TOTAL_MASS / NPTS           # kg
GRAVITY = np.array([0.0, 0.0, -9.81])       # m/s^2, z up

AIR_DENSITY = 1.225                         # kg/m^3
CD_NORMAL = 1.0                             # pressure (normal) drag coefficient
CD_TANGENT = 0.02                           # skin friction coefficient
AIR_DAMPING = 0.2                           # 1/s, viscous/internal energy loss

COMPLIANCE_STRETCH = 1e-3                   # m/N, wool: nearly inextensible
COMPLIANCE_SHEAR = 1e-2                     # m/N
BEND_STIFFNESS = 0.2                        # N/m, soft bending resistance

N_SUBSTEPS = 8
N_ITERATIONS = 8
MAX_SPEED = 60.0                            # m/s safety clamp

_TOPO = None


# ----------------------------------------------------------------------------
# Topology (computed once)
# ----------------------------------------------------------------------------
def _topology():
    global _TOPO
    if _TOPO is not None:
        return _TOPO

    idx = np.arange(NPTS).reshape(ROWS, COLS)

    pairs, kinds = [], []

    def add(a, b, kind):
        pairs.append(np.stack([a.ravel(), b.ravel()], axis=1))
        kinds.append(np.full(a.size, kind, dtype=np.int64))

    # kind 0: stretch (structural), kind 1: shear
    add(idx[:, :-1], idx[:, 1:], 0)    # horizontal
    add(idx[:-1, :], idx[1:, :], 0)    # vertical
    add(idx[:-1, :-1], idx[1:, 1:], 1)  # diagonal
    add(idx[:-1, 1:], idx[1:, :-1], 1)  # anti-diagonal

    E = np.concatenate(pairs)
    kind = np.concatenate(kinds)

    # Greedy graph colouring: edges of one colour share no particle.
    colour = np.empty(len(E), dtype=np.int64)
    used = [set() for _ in range(NPTS)]
    for e, (a, b) in enumerate(E.tolist()):
        forbidden = used[a] | used[b]
        c = 0
        while c in forbidden:
            c += 1
        colour[e] = c
        used[a].add(c)
        used[b].add(c)

    # Bending pairs (two apart, straight line)
    BP = np.concatenate([
        np.stack([idx[:, :-2].ravel(), idx[:, 2:].ravel()], axis=1),
        np.stack([idx[:-2, :].ravel(), idx[2:, :].ravel()], axis=1),
    ])

    # Triangles of each quad
    A = idx[:-1, :-1].ravel()
    B = idx[1:, :-1].ravel()
    C = idx[:-1, 1:].ravel()
    D = idx[1:, 1:].ravel()
    tris = np.concatenate([np.stack([A, B, C], axis=1),
                           np.stack([B, D, C], axis=1)])

    _TOPO = (E, kind, colour, BP, tris)
    return _TOPO


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def _scatter(idx, vecs):
    """Sum (K,3) vectors into (NPTS,3) at particle indices idx (K,)."""
    out = np.empty((NPTS, 3))
    for c in range(3):
        out[:, c] = np.bincount(idx, weights=vecs[:, c], minlength=NPTS)
    return out


def _aero_force(p, v, tris, wind, t):
    """Aerodynamic force on every particle (N, 3)."""
    x = p[tris]                                   # (T,3,3)
    e1 = x[:, 1] - x[:, 0]
    e2 = x[:, 2] - x[:, 0]
    cr = np.cross(e1, e2)
    a2 = np.linalg.norm(cr, axis=1)
    area = 0.5 * a2
    nrm = cr / np.maximum(a2, 1e-18)[:, None]     # unit normal (sign irrelevant)

    vel = v[tris].mean(axis=1)
    cen = x.mean(axis=1)

    # Mild spatio-temporal gust so the wind is not perfectly uniform.
    gust = 1.0 + 0.2 * np.sin(2 * np.pi * 0.5 * t + 8.0 * (-cen[:, 2])) \
               * np.cos(2 * np.pi * 0.3 * t + 5.0 * cen[:, 1])

    vr = np.zeros_like(cen)
    vr[:, 0] = wind * gust
    vr -= vel

    vn = np.einsum('ij,ij->i', vr, nrm)           # normal component
    vtan = vr - vn[:, None] * nrm                 # tangential component
    vtn = np.linalg.norm(vtan, axis=1)

    # Double-sided pressure drag along the normal + skin friction.
    f = 0.5 * AIR_DENSITY * area[:, None] * (
        CD_NORMAL * (np.abs(vn) * vn)[:, None] * nrm
        + CD_TANGENT * vtn[:, None] * vtan
    )
    return _scatter(tris.ravel(), np.repeat(f / 3.0, 3, axis=0))


def _bend_force(p, ba, bb, L0):
    """Soft spring resisting bending (particle pairs two apart)."""
    d = p[ba] - p[bb]
    L = np.maximum(np.linalg.norm(d, axis=1), 1e-12)
    n = d / L[:, None]
    fa = (-BEND_STIFFNESS * (L - L0))[:, None] * n
    return _scatter(np.concatenate([ba, bb]), np.concatenate([fa, -fa]))


# ----------------------------------------------------------------------------
# Public interface
# ----------------------------------------------------------------------------
def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres, one frame every 1/fps s;
    frame 0 is the initial state. Use any internal time step you like."""
    n_frames = int(duration * fps) + 1
    dt = 1.0 / (fps * N_SUBSTEPS)

    E, kind, colour, BP, tris = _topology()

    # Initial state: hanging straight down, at rest.
    rows, cols = np.meshgrid(np.arange(ROWS), np.arange(COLS), indexing='ij')
    p0 = np.zeros((NPTS, 3))
    p0[:, 1] = (cols * SPACING).ravel()
    p0[:, 2] = -(rows * SPACING).ravel()

    # Pinned top edge.
    pinned = np.zeros(NPTS, dtype=bool)
    pinned[:COLS] = True
    winv = np.where(pinned, 0.0, 1.0 / PARTICLE_MASS)  # inverse masses

    # Constraint rest lengths and XPBD compliances (alpha / dt^2).
    L_E = np.linalg.norm(p0[E[:, 0]] - p0[E[:, 1]], axis=1)
    alpha_tilde = np.where(kind == 0, COMPLIANCE_STRETCH, COMPLIANCE_SHEAR) / dt ** 2

    groups = []
    for c in range(int(colour.max()) + 1):
        sel = np.nonzero(colour == c)[0]
        a = E[sel, 0]
        b = E[sel, 1]
        wa = winv[a]
        wb = winv[b]
        groups.append((
            sel, a, b,
            wa[:, None], wb[:, None], wa + wb,
            L_E[sel], alpha_tilde[sel],
        ))

    ba = BP[:, 0]
    bb = BP[:, 1]
    L_B = np.linalg.norm(p0[ba] - p0[bb], axis=1)

    lam = np.zeros(len(E))

    p = p0.copy()
    v = np.zeros_like(p0)

    out = np.empty((n_frames, ROWS, COLS, 3))
    out[0] = p0.reshape(ROWS, COLS, 3)

    damp = np.exp(-AIR_DAMPING * dt)
    t = 0.0

    for f in range(1, n_frames):
        for _ in range(N_SUBSTEPS):
            # External forces (aerodynamics + soft bending), then gravity.
            force = _aero_force(p, v, tris, wind_speed, t)
            force += _bend_force(p, ba, bb, L_B)
            v = v + dt * (force * winv[:, None] + GRAVITY)
            v *= damp
            v[pinned] = 0.0
            v = np.clip(v, -MAX_SPEED, MAX_SPEED)

            # Predict positions.
            p_old = p.copy()
            p += dt * v
            p[pinned] = p0[pinned]

            # XPBD constraint projection.
            lam[:] = 0.0
            for _ in range(N_ITERATIONS):
                for sel, a, b, wa, wb, wsum, L0, at in groups:
                    d = p[a] - p[b]
                    L = np.maximum(np.linalg.norm(d, axis=1), 1e-12)
                    n = d / L[:, None]
                    C = L - L0
                    l = lam[sel]
                    dl = (-C - at * l) / (wsum + at)
                    lam[sel] = l + dl
                    corr = dl[:, None] * n
                    p[a] += wa * corr
                    p[b] -= wb * corr

            p[pinned] = p0[pinned]

            # Velocities from position change.
            v = (p - p_old) / dt
            v[pinned] = 0.0
            t += dt

        out[f] = p.reshape(ROWS, COLS, 3)

    return out
