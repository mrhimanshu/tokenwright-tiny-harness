"""Wool scarf in wind: implicit (BDF2) cloth with quasi-steady aerodynamics."""
import numpy as np

ROWS, COLS = 144, 52
DS = 0.01                      # grid spacing, m
MASS = 0.15 / (ROWS * COLS)    # mass per point, kg
G = 9.81
RHO_AIR = 1.2

K_STRETCH = 4000.0             # warp/weft spring stiffness, N/m
K_SHEAR = 40.0                 # diagonal spring stiffness, N/m (fabric shears easily)
K_BEND = 0.15                  # B / DS^2 with B = 1.5e-5 N m
C_BEND = 2.0e-4                # internal friction in bending, N s/m

CN, CL, CF = 1.2, 0.3, 0.03    # pressure drag, incidence lift, skin friction
THICK = 0.0075                 # self-contact distance, m


def _path_laplacian(n, pinned_start):
    L = 2.0 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1)
    L[-1, -1] = 1.0
    if not pinned_start:
        L[0, 0] = 1.0
    return L


def _add_spring(F, x, a, b, rest, k):
    """Add spring forces between x[a] and x[b] (equal and opposite)."""
    e = x[b] - x[a]
    length = np.sqrt(np.einsum("ijk,ijk->ij", e, e))
    f = e * (k * (1.0 - rest / np.maximum(length, 1e-9)))[..., None]
    F[a] += f
    F[b] -= f


def _internal_forces(x, q):
    """Stretch and shear forces from x; bending forces from q (linear)."""
    F = np.zeros_like(x)
    s = slice(None)
    lo, hi = slice(None, -1), slice(1, None)
    _add_spring(F, x, (lo, s), (hi, s), DS, K_STRETCH)
    _add_spring(F, x, (s, lo), (s, hi), DS, K_STRETCH)
    diag = DS * np.sqrt(2.0)
    _add_spring(F, x, (lo, lo), (hi, hi), diag, K_SHEAR)
    _add_spring(F, x, (lo, hi), (hi, lo), diag, K_SHEAR)

    d = q[2:] - 2.0 * q[1:-1] + q[:-2]
    F[2:] -= d
    F[1:-1] += 2.0 * d
    F[:-2] -= d
    d = q[:, 2:] - 2.0 * q[:, 1:-1] + q[:, :-2]
    F[:, 2:] -= d
    F[:, 1:-1] += 2.0 * d
    F[:, :-2] -= d
    return F


class _Gusts:
    """Weak divergence-free eddies carried downstream; zero mean, scales with wind."""

    def __init__(self, speed):
        rng = np.random.default_rng(7)
        n = 7
        wavelength = np.geomspace(1.3, 0.22, n)
        direction = rng.normal(size=(n, 3))
        direction[:, 0] = np.abs(direction[:, 0]) + 0.8
        direction /= np.linalg.norm(direction, axis=1)[:, None]
        self.k = direction * (2.0 * np.pi / wavelength)[:, None]
        amp = np.cross(direction, rng.normal(size=(n, 3)))
        amp /= np.linalg.norm(amp, axis=1)[:, None]
        weight = (wavelength / wavelength[0]) ** (1.0 / 3.0)
        weight *= 0.11 * abs(speed) / np.sqrt(0.5 * np.sum(weight ** 2))
        self.amp = amp * weight[:, None]
        self.omega = self.k[:, 0] * speed
        self.phase = rng.uniform(0.0, 2.0 * np.pi, n)
        self.mean = np.array([speed, 0.0, 0.0])

    def __call__(self, p, t):
        arg = p @ self.k.T - self.omega * t + self.phase
        return self.mean + np.sin(arg) @ self.amp


def _air_forces(x, v, wind, t, h):
    """Per-point aerodynamic force, evaluated on each grid quad."""
    a, b, c, d = x[:-1, :-1], x[:-1, 1:], x[1:, :-1], x[1:, 1:]
    normal = np.cross(d - a, b - c)
    twice_area = np.sqrt(np.einsum("ijk,ijk->ij", normal, normal))
    normal /= np.maximum(twice_area, 1e-12)[..., None]
    area = 0.5 * twice_area

    centre = 0.25 * (a + b + c + d)
    vq = 0.25 * (v[:-1, :-1] + v[:-1, 1:] + v[1:, :-1] + v[1:, 1:])
    rel = wind(centre, t) - vq
    vn = np.einsum("ijk,ijk->ij", rel, normal)
    tang = rel - vn[..., None] * normal
    vt = np.sqrt(np.einsum("ijk,ijk->ij", tang, tang))
    speed = np.sqrt(vn * vn + vt * vt)

    half = 0.5 * RHO_AIR * area
    fq = 0.25 * ((half * vn * (CN * np.abs(vn) + CL * vt))[..., None] * normal
                 + (half * CF * speed)[..., None] * tang)
    cq = 0.25 * half * (2.0 * CN * np.abs(vn) + CL * vt + CF * speed)

    F = np.zeros_like(x)
    damp = np.zeros(x.shape[:2])
    for sl in ((slice(None, -1), slice(None, -1)), (slice(None, -1), slice(1, None)),
               (slice(1, None), slice(None, -1)), (slice(1, None), slice(1, None))):
        F[sl] += fq
        damp[sl] += cq
    # Only acts in extreme winds, where an explicit drag step would overshoot.
    F /= np.maximum(1.0, 2.0 * h * damp / MASS)[..., None]
    return F


def _self_contact(x, v, x_prev, h):
    """Inelastic point-point repulsion using a sorted spatial hash (in place)."""
    p = x.reshape(-1, 3)
    n = len(p)
    cell = np.floor(p / THICK).astype(np.int64)
    cell -= cell.min(axis=0) - 1
    dims = cell.max(axis=0) + 2
    key = (cell[:, 0] * dims[1] + cell[:, 1]) * dims[2] + cell[:, 2]
    order = np.argsort(key, kind="stable")
    sk = key[order]

    # Own cell plus half of the 26 neighbours, so each pair is found once.
    offsets = np.array([(i * dims[1] + j) * dims[2] + m
                        for i in (-1, 0, 1) for j in (-1, 0, 1) for m in (-1, 0, 1)])
    offsets = offsets[offsets >= 0]
    target = (sk[None, :] + offsets[:, None]).ravel()
    start = np.searchsorted(sk, target, "left")
    count = np.searchsorted(sk, target, "right") - start
    total = int(count.sum())
    a = np.repeat(np.tile(np.arange(n), len(offsets)), count)
    b = np.repeat(start - (np.cumsum(count) - count), count) + np.arange(total)
    same_cell = np.repeat(np.repeat(offsets == 0, n), count)
    keep = ~same_cell | (a < b)
    i, j = order[a[keep]], order[b[keep]]

    far = (np.abs(i // COLS - j // COLS) > 2) | (np.abs(i % COLS - j % COLS) > 2)
    i, j = i[far], j[far]
    e = p[i] - p[j]
    dist = np.sqrt(np.einsum("ij,ij->i", e, e))
    near = (dist < THICK) & (dist > 1e-9)
    if not near.any():
        return
    i, j, e, dist = i[near], j[near], e[near], dist[near]
    nrm = e / dist[:, None]

    vel = v.reshape(-1, 3)
    approach = np.minimum(np.einsum("ij,ij->i", vel[i] - vel[j], nrm), 0.0)
    push = (0.2 * (THICK - dist))[:, None] * nrm
    kick = (-0.4 * approach)[:, None] * nrm

    contacts = np.bincount(i, minlength=n) + np.bincount(j, minlength=n)
    scale = 1.0 / np.maximum(1.0, 0.5 * contacts)
    pair_scale = np.minimum(scale[i], scale[j])[:, None]   # symmetric: conserves momentum
    push *= pair_scale
    kick *= pair_scale

    dp = np.stack([np.bincount(i, push[:, c], n) - np.bincount(j, push[:, c], n)
                   for c in range(3)], axis=1).reshape(x.shape)
    dv = np.stack([np.bincount(i, kick[:, c], n) - np.bincount(j, kick[:, c], n)
                   for c in range(3)], axis=1).reshape(x.shape)
    dp[0] = 0.0
    dv[0] = 0.0
    x += dp
    v += dv
    x_prev += dp - h * dv     # position shift adds no velocity; impulse does


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions (frames, 144, 52, 3) in metres; frame 0 is the initial state."""
    n_frames = int(duration * fps) + 1
    substeps = max(1, int(np.ceil(300.0 / fps - 1e-9)))
    h = 1.0 / (fps * substeps)
    iterations = 8

    x = np.zeros((ROWS, COLS, 3))
    x[..., 1] = DS * np.arange(COLS)[None, :]
    x[..., 2] = -DS * np.arange(ROWS)[:, None]
    v = np.zeros_like(x)
    x_prev, v_prev = x.copy(), v.copy()
    pinned = x[0].copy()

    lam_r, Ur = np.linalg.eigh(_path_laplacian(ROWS - 1, True))
    lam_c, Uc = np.linalg.eigh(_path_laplacian(COLS, False))
    lap = lam_r[:, None] + lam_c[None, :]
    lap2 = lam_r[:, None] ** 2 + lam_c[None, :] ** 2

    wind = _Gusts(float(wind_speed))
    gravity = np.array([0.0, 0.0, -G])
    out = np.empty((n_frames, ROWS, COLS, 3))
    out[0] = x
    step = 0

    for frame in range(1, n_frames):
        for _ in range(substeps):
            if step == 0:      # backward Euler start-up
                he, x_bar, v_bar = h, x.copy(), v.copy()
            else:              # BDF2
                he = 2.0 * h / 3.0
                x_bar = (4.0 * x - x_prev) / 3.0
                v_bar = (4.0 * v - v_prev) / 3.0

            acc = gravity + _air_forces(x, v, wind, step * h, h) / MASS
            y = x_bar + he * v_bar + he * he * acc
            y[0] = pinned

            inertia = MASS / he ** 2
            # Majorises the true Hessian, so the iteration cannot diverge.
            denom = inertia + (K_STRETCH + 2.0 * K_SHEAR) * lap + (K_BEND + C_BEND / he) * lap2

            z = y.copy()
            for _ in range(iterations):
                q = K_BEND * z + (C_BEND / he) * (z - x_bar)
                res = inertia * (y - z) + _internal_forces(z, q)
                modal = Ur.T @ res[1:].transpose(2, 0, 1) @ Uc
                z[1:] += (Ur @ (modal / denom) @ Uc.T).transpose(1, 2, 0)

            v_new = (z - x_bar) / he
            v_new[0] = 0.0
            x_prev, v_prev = x, v
            x, v = z, v_new
            _self_contact(x, v, x_prev, h)
            step += 1
        out[frame] = x

    return out
