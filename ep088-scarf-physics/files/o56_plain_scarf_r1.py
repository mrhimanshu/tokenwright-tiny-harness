"""Wool scarf blowing in the wind: explicit mass-spring cloth, numpy only."""
import math

import numpy as np

# ---- scarf -----------------------------------------------------------------
ROWS, COLS = 144, 52
H = 0.01                                   # point spacing, m
N = ROWS * COLS
MASS = 0.15 / N                            # kg per point
AREA = (ROWS - 1) * (COLS - 1) * H * H / N  # m^2 per point
G = 9.81

# ---- fabric (spring constants in N/m, dashpots in N s/m) --------------------
K_WARP = 1400.0       # along the length: carries the load, barely stretches
K_WEFT = 900.0        # across the width
K_SHEAR = 60.0        # diagonals: woven cloth shears fairly easily
C_STRETCH = 0.02      # damping of thread stretching only (not of swinging)
K_BEND = 0.3          # = B / H^2 with bending rigidity B = 3e-5 N m
TAU_BEND = 0.002      # bending damping time, s

# ---- air -------------------------------------------------------------------
RHO = 1.2
C_NORMAL = 1.3        # pressure drag coefficient
C_SKIN = 0.04         # skin friction, both sides together
TURBULENCE = 0.12     # rms gust per component / mean wind speed

# ---- self contact ----------------------------------------------------------
CONTACT_DIST = 0.008
SEARCH_DIST = 0.012
K_CONTACT = 60.0
C_CONTACT = 0.003

# ---- time stepping ---------------------------------------------------------
BASE_RATE = 12000.0   # steps per second; the stiffnesses above rely on this
AERO_EVERY = 4
GUST_EVERY = 20
CONTACT_EVERY = 12


def _make_gusts(speed):
    """Divergence-free sine modes, carried along by the mean wind."""
    rng = np.random.default_rng(7)
    n = 10
    wavelength = np.geomspace(0.2, 1.6, n)
    d = rng.normal(size=(n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    k = d * (2.0 * np.pi / wavelength)[:, None]
    a = np.cross(d, rng.normal(size=(n, 3)))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    a *= (wavelength ** (1.0 / 3.0))[:, None]
    a *= TURBULENCE * abs(speed) / math.sqrt(np.sum(a * a) / 6.0)
    phi = rng.uniform(0.0, 2.0 * np.pi, n)
    return k, a, phi


def _normals(X):
    """Unit normals at the points; X has shape (3, ROWS, COLS)."""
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
    n /= np.sqrt(np.einsum('kij,kij->ij', n, n)) + 1e-12
    return n


def _find_pairs(P):
    """Pairs of points closer than SEARCH_DIST that are not fabric neighbours."""
    q = np.floor((P - P.min(axis=0)) / SEARCH_DIST).astype(np.int64) + 1
    ny = int(q[:, 1].max()) + 2
    nz = int(q[:, 2].max()) + 2
    key = (q[:, 0] * ny + q[:, 1]) * nz + q[:, 2]
    order = np.argsort(key)
    sk = key[order]
    idx = np.arange(N)
    out_i, out_j = [], []
    for dx, dy in ((0, 0), (0, 1), (1, -1), (1, 0), (1, 1)):
        if dx == 0 and dy == 0:
            lo = idx + 1
            hi = np.searchsorted(sk, sk + 1, side='right')
        else:
            off = (dx * ny + dy) * nz
            lo = np.searchsorted(sk, sk + off - 1, side='left')
            hi = np.searchsorted(sk, sk + off + 1, side='right')
        cnt = hi - lo
        total = int(cnt.sum())
        if total == 0:
            continue
        a = np.repeat(idx, cnt)
        b = np.arange(total) + np.repeat(lo - (np.cumsum(cnt) - cnt), cnt)
        i, j = order[a], order[b]
        far = ((np.abs(i // COLS - j // COLS) > 2)
               | (np.abs(i % COLS - j % COLS) > 2))
        i, j = i[far], j[far]
        if i.size == 0:
            continue
        d = P[j] - P[i]
        near = np.einsum('ij,ij->i', d, d) < SEARCH_DIST ** 2
        if near.any():
            out_i.append(i[near])
            out_j.append(j[near])
    if not out_i:
        return None
    return np.concatenate(out_i), np.concatenate(out_j)


def _add_contacts(F, X, V, pairs):
    i, j = pairs
    Xf, Vf = X.reshape(3, N), V.reshape(3, N)
    d = Xf[:, j] - Xf[:, i]
    dist = np.sqrt(np.einsum('ij,ij->j', d, d))
    hit = dist < CONTACT_DIST
    if not hit.any():
        return
    i, j, d = i[hit], j[hit], d[:, hit]
    dist = np.maximum(dist[hit], 1e-6)
    # Repulsion, plus damping of relative motion (acts as cloth friction).
    f = d * (K_CONTACT * (CONTACT_DIST - dist) / dist)
    f -= C_CONTACT * (Vf[:, j] - Vf[:, i])
    Ff = F.reshape(3, N)
    for c in range(3):
        Ff[c] += (np.bincount(j, f[c], minlength=N)
                  - np.bincount(i, f[c], minlength=N))


def _add_springs(F, Xa, Xb, Va, Vb, Fa, Fb, rest, k, c):
    """Damped springs between matching points; Fa and Fb are views into F."""
    d = Xb - Xa
    l2 = np.einsum('kij,kij->ij', d, d)
    np.maximum(l2, 1e-10, out=l2)
    s = k * (1.0 - rest / np.sqrt(l2))
    if c:
        s += c * np.einsum('kij,kij->ij', d, Vb - Va) / l2
    d *= s
    Fa += d
    Fb -= d


def _add_bending(F, W, kb):
    d = W[:, 2:] + W[:, :-2]
    d -= 2.0 * W[:, 1:-1]
    d *= kb
    F[:, 2:] -= d
    F[:, :-2] -= d
    d *= 2.0
    F[:, 1:-1] += d

    d = W[:, :, 2:] + W[:, :, :-2]
    d -= 2.0 * W[:, :, 1:-1]
    d *= kb
    F[:, :, 2:] -= d
    F[:, :, :-2] -= d
    d *= 2.0
    F[:, :, 1:-1] += d


def simulate(duration: float = 4.0, wind_speed: float = 5.0,
             fps: int = 30) -> np.ndarray:
    """Return positions of shape (int(duration*fps) + 1, 144, 52, 3) in metres,
    one frame every 1/fps s; frame 0 is the initial state."""
    n_frames = int(duration * fps)
    U = float(wind_speed)

    # In strong wind use smaller steps and stiffer threads, so that the larger
    # loads still do not stretch the scarf visibly.
    scale = min(max(abs(U) / 8.0, 1.0), 2.0)
    n_sub = max(1, math.ceil(BASE_RATE * scale / fps))
    dt = 1.0 / (fps * n_sub)
    k_warp = K_WARP * scale ** 2
    k_weft = K_WEFT * scale ** 2
    c_stretch = C_STRETCH * scale

    X = np.zeros((3, ROWS, COLS))
    X[1] = H * np.arange(COLS)[None, :]
    X[2] = -H * np.arange(ROWS)[:, None]
    V = np.zeros_like(X)
    F = np.empty_like(X)

    # The given 1 cm spacing is that of the scarf already hanging at rest, so
    # the unloaded thread is shorter by the tiny stretch due to its own weight.
    points_below = (ROWS - 1 - np.arange(ROWS - 1)).astype(float)
    rest_warp = (H - MASS * G * points_below / k_warp)[:, None]
    rest_diag = H * math.sqrt(2.0)

    frames = np.empty((n_frames + 1, ROWS, COLS, 3))
    frames[0] = X.transpose(1, 2, 0)

    windy = U != 0.0
    if windy:
        gust_k, gust_a, gust_phi = _make_gusts(U)
    wind = np.zeros_like(X)
    F_ext = np.zeros_like(X)
    normal = _normals(X)
    pairs = None
    q_area = 0.5 * RHO * AREA
    step = 0

    for frame in range(1, n_frames + 1):
        for _ in range(n_sub):
            # Wind field at the points
            if windy and step % GUST_EVERY == 0:
                phase = X.reshape(3, N).T @ gust_k.T
                phase += gust_phi - gust_k[:, 0] * (U * step * dt)
                wind[:] = (np.sin(phase) @ gust_a).T.reshape(3, ROWS, COLS)
                wind[0] += U

            # Gravity and air forces, from the air speed relative to the cloth
            if step % AERO_EVERY == 0:
                normal = _normals(X)
                rel = wind - V
                speed = np.sqrt(np.einsum('kij,kij->ij', rel, rel))
                vn = np.einsum('kij,kij->ij', rel, normal)
                cn = C_NORMAL * (0.35 * speed + 0.65 * np.abs(vn))
                skin = C_SKIN * speed
                F_ext = normal * (q_area * (cn - skin) * vn)
                F_ext += rel * (q_area * skin)
                F_ext[2] -= MASS * G

            # Contact candidates, only when the scarf is folded over somewhere
            if step % CONTACT_EVERY == 0:
                mean_n = normal.mean(axis=(1, 2))
                mean_n /= np.linalg.norm(mean_n) + 1e-12
                if np.tensordot(mean_n, normal, axes=1).min() < 0.2:
                    pairs = _find_pairs(X.reshape(3, N).T)
                else:
                    pairs = None

            F[:] = F_ext
            _add_springs(F, X[:, :-1], X[:, 1:], V[:, :-1], V[:, 1:],
                         F[:, :-1], F[:, 1:], rest_warp, k_warp, c_stretch)
            _add_springs(F, X[:, :, :-1], X[:, :, 1:],
                         V[:, :, :-1], V[:, :, 1:],
                         F[:, :, :-1], F[:, :, 1:], H, k_weft, c_stretch)
            _add_springs(F, X[:, :-1, :-1], X[:, 1:, 1:], None, None,
                         F[:, :-1, :-1], F[:, 1:, 1:],
                         rest_diag, K_SHEAR, 0.0)
            _add_springs(F, X[:, :-1, 1:], X[:, 1:, :-1], None, None,
                         F[:, :-1, 1:], F[:, 1:, :-1],
                         rest_diag, K_SHEAR, 0.0)
            _add_bending(F, X + TAU_BEND * V, K_BEND)
            if pairs is not None:
                _add_contacts(F, X, V, pairs)

            # Symplectic Euler; the top row is tied to the pole
            F *= dt / MASS
            V += F
            V[:, 0] = 0.0
            X += dt * V
            step += 1

        frames[frame] = X.transpose(1, 2, 0)

    return frames
