"""Wool scarf in the wind: implicit mass-spring cloth (numpy only).

Time integration is backward Euler, solved by an accelerated majorise-minimise
(Projective-Dynamics-like) iteration. The system matrix is a grid Laplacian,
which is separable and therefore inverted exactly by two small eigenbases.
Internal layout of all state arrays is (xyz, row, column).
"""
import numpy as np

ROWS, COLS = 144, 52
SPACING = 0.01
MASS = 0.15 / (ROWS * COLS)          # kg per point
GRAVITY = 9.81

K_STRETCH = 1500.0                   # N/m, warp and weft
K_SHEAR = 18.0                       # N/m, diagonals
K_BEND = 0.22                        # N/m, second differences

AIR_DENSITY = 1.2
C_NORMAL = 1.15                      # pressure drag coefficient
C_TANGENT = 0.06                     # skin friction coefficient

THICKNESS = 0.0075                   # self-collision distance
SEARCH_RADIUS = 0.016                # candidate pair radius
SUBSTEP_RATE = 480                   # minimum internal steps per second
ITERATIONS = 8


def _laplacian_eig(n, pinned_start):
    """Eigen-decomposition of a path-graph Laplacian."""
    lap = 2.0 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1)
    lap[-1, -1] = 1.0
    if not pinned_start:
        lap[0, 0] = 1.0
    return np.linalg.eigh(lap)


def _spring(res, x, sa, sb, rest, k):
    """Add the forces of one family of springs to res."""
    d = x[sb] - x[sa]
    length = np.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
    d *= k * (1.0 - rest / np.maximum(length, 1e-9))
    res[sa] += d
    res[sb] -= d


def _elastic_forces(x):
    res = np.zeros_like(x)
    all_ = slice(None)
    lo, hi = slice(None, -1), slice(1, None)
    _spring(res, x, (all_, lo, all_), (all_, hi, all_), SPACING, K_STRETCH)
    _spring(res, x, (all_, all_, lo), (all_, all_, hi), SPACING, K_STRETCH)
    diag = SPACING * np.sqrt(2.0)
    _spring(res, x, (all_, lo, lo), (all_, hi, hi), diag, K_SHEAR)
    _spring(res, x, (all_, lo, hi), (all_, hi, lo), diag, K_SHEAR)

    s = K_BEND * (x[:, :-2] - 2.0 * x[:, 1:-1] + x[:, 2:])
    res[:, :-2] -= s
    res[:, 1:-1] += 2.0 * s
    res[:, 2:] -= s
    s = K_BEND * (x[:, :, :-2] - 2.0 * x[:, :, 1:-1] + x[:, :, 2:])
    res[:, :, :-2] -= s
    res[:, :, 1:-1] += 2.0 * s
    res[:, :, 2:] -= s
    return res


def _wind_field(x, t, speed):
    """Mean flow plus gusts and eddies that are carried downstream."""
    rng = np.random.default_rng(7)
    ramp = min(1.0, t / 0.6)
    ramp = ramp * ramp * (3.0 - 2.0 * ramp)
    wind = np.zeros_like(x)
    gust = 1.0 + 0.16 * np.sin(2.1 * t + 0.3) + 0.10 * np.sin(5.3 * t + 1.7)
    wind[0] = gust
    for n in range(9):
        wavelength = 0.9 * 0.82 ** n
        direction = rng.normal(size=3)
        direction[0] *= 0.5
        direction /= np.linalg.norm(direction)
        k = 2.0 * np.pi / wavelength * direction
        # velocity is perpendicular to the wave vector (divergence free)
        amp = np.cross(direction, rng.normal(size=3))
        amp *= 0.20 * (wavelength / 0.9) ** 0.33 / np.linalg.norm(amp)
        # frozen turbulence moving with the mean flow
        omega = k[0] * speed + rng.uniform(-2.0, 2.0)
        phase = (k[0] * x[0] + k[1] * x[1] + k[2] * x[2]
                 - omega * t + rng.uniform(0.0, 2.0 * np.pi))
        wind += amp[:, None, None] * np.sin(phase)
    return wind * (speed * ramp)


def _aero_forces(x, v, wind):
    du = np.gradient(x, axis=1)
    dv = np.gradient(x, axis=2)
    normal = np.empty_like(x)
    normal[0] = du[1] * dv[2] - du[2] * dv[1]
    normal[1] = du[2] * dv[0] - du[0] * dv[2]
    normal[2] = du[0] * dv[1] - du[1] * dv[0]
    normal /= np.sqrt((normal ** 2).sum(axis=0)) + 1e-12

    rel = wind - v
    vn = (rel * normal).sum(axis=0)
    tangent = rel - vn * normal
    speed = np.sqrt((rel ** 2).sum(axis=0))
    q = 0.5 * AIR_DENSITY * SPACING ** 2
    force = q * (C_NORMAL * vn * np.abs(vn) * normal
                 + C_TANGENT * speed * tangent)
    # boundary points own less area
    force[:, -1, :] *= 0.5
    force[:, :, 0] *= 0.5
    force[:, :, -1] *= 0.5
    return force


def _find_pairs(x):
    """Spatial-hash search for nearby points that are not grid neighbours."""
    p = x.reshape(3, -1).T
    cell = np.floor(p / SEARCH_RADIUS).astype(np.int64)
    cell -= cell.min(axis=0) - 1
    dims = cell.max(axis=0) + 2
    key = (cell[:, 0] * dims[1] + cell[:, 1]) * dims[2] + cell[:, 2]
    order = np.argsort(key, kind="stable")
    sorted_key = key[order]
    sorted_query = sorted_key  # sorted queries make searchsorted much faster

    first, second = [], []
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            # three consecutive z cells are one contiguous key range
            base = sorted_query + (ox * dims[1] + oy) * dims[2]
            start = np.searchsorted(sorted_key, base - 1, side="left")
            stop = np.searchsorted(sorted_key, base + 1, side="right")
            count = stop - start
            total = int(count.sum())
            if total == 0:
                continue
            a = np.repeat(order, count)
            offset = np.arange(total) - np.repeat(np.cumsum(count) - count, count)
            b = order[np.repeat(start, count) + offset]
            keep = a < b
            a, b = a[keep], b[keep]
            keep = ((np.abs(a // COLS - b // COLS) > 2)
                    | (np.abs(a % COLS - b % COLS) > 2))
            a, b = a[keep], b[keep]
            d = p[a] - p[b]
            keep = np.einsum("ij,ij->i", d, d) < SEARCH_RADIUS ** 2
            first.append(a[keep])
            second.append(b[keep])
    if not first:
        empty = np.zeros(0, dtype=np.int64)
        return empty, empty
    return np.concatenate(first), np.concatenate(second)


def _collide(x, prev, pairs):
    """Separate close pairs and remove part of their relative motion."""
    a, b = pairs
    if a.size == 0:
        return
    n = ROWS * COLS
    flat = x.reshape(3, n)
    old = prev.reshape(3, n)
    d = flat[:, a] - flat[:, b]
    dist2 = (d * d).sum(axis=0)
    hit = np.nonzero(dist2 < THICKNESS ** 2)[0]
    if hit.size == 0:
        return
    a, b, d = a[hit], b[hit], d[:, hit]
    dist = np.sqrt(dist2[hit])
    # use the previous separation as the side to keep, to resist tunnelling
    d_old = old[:, a] - old[:, b]
    side = np.where((d * d_old).sum(axis=0) < 0.0, -1.0, 1.0)
    normal = d * side / np.maximum(dist, 1e-9)
    push = 0.5 * (THICKNESS - side * dist) * normal
    push = np.clip(push, -0.5 * THICKNESS, 0.5 * THICKNESS)
    # friction and inelastic contact
    slip = (flat[:, a] - old[:, a]) - (flat[:, b] - old[:, b])
    push -= 0.08 * slip

    weight_a = (a >= COLS).astype(float)   # pinned points never move
    weight_b = (b >= COLS).astype(float)
    count = np.bincount(a, minlength=n) + np.bincount(b, minlength=n)
    scale = 1.0 / np.maximum(1.0, 0.6 * count)
    for c in range(3):
        corr = (np.bincount(a, push[c] * weight_a, minlength=n)
                - np.bincount(b, push[c] * weight_b, minlength=n))
        flat[c] += corr * scale


def simulate(duration: float = 4.0, wind_speed: float = 5.0, fps: int = 30) -> np.ndarray:
    """Return positions (frames, 144, 52, 3) in metres, one every 1/fps s."""
    n_frames = int(duration * fps)
    substeps = max(1, int(np.ceil(SUBSTEP_RATE / fps)))
    dt = 1.0 / (fps * substeps)

    rows, cols = np.meshgrid(np.arange(ROWS), np.arange(COLS), indexing="ij")
    x = np.zeros((3, ROWS, COLS))
    x[1] = SPACING * cols
    x[2] = -SPACING * rows
    v = np.zeros_like(x)
    pinned = x[:, 0:1, :].copy()

    # system matrix: inertia + an upper bound of the elastic Hessian
    lam_r, ur = _laplacian_eig(ROWS - 1, True)
    lam_c, uc = _laplacian_eig(COLS, False)
    inertia = MASS / dt ** 2
    stiffness = K_STRETCH + 4.0 * K_SHEAR + 4.0 * K_BEND
    denom = inertia + stiffness * (lam_r[:, None] + lam_c[None, :])
    ur_t, uc_t = ur.T.copy(), uc.T.copy()

    max_reach = 1.003 * SPACING * np.arange(ROWS)[:, None]

    out = np.empty((n_frames + 1, ROWS, COLS, 3))
    out[0] = x.transpose(1, 2, 0)

    step = 0
    wind = np.zeros_like(x)
    pairs = _find_pairs(x)
    for frame in range(1, n_frames + 1):
        for _ in range(substeps):
            t = step * dt
            if step % 4 == 0:
                wind = _wind_field(x, t, wind_speed)
                pairs = _find_pairs(x)

            force = _aero_forces(x, v, wind)
            force[2] -= MASS * GRAVITY
            target = x + dt * v + dt * dt / MASS * force
            target[:, 0:1, :] = pinned

            # accelerated implicit solve
            cur = target.copy()
            look = cur
            momentum = 1.0
            for _it in range(ITERATIONS):
                res = _elastic_forces(look)
                res -= inertia * (look - target)
                modal = (ur_t @ res[:, 1:, :] @ uc) / denom
                new = look.copy()
                new[:, 1:, :] += ur @ modal @ uc_t
                next_momentum = 0.5 * (1.0 + np.sqrt(1.0 + 4.0 * momentum ** 2))
                look = new + (momentum - 1.0) / next_momentum * (new - cur)
                cur, momentum = new, next_momentum
            new = cur

            _collide(new, x, pairs)

            # long-range tethers: no point may get farther from the pole
            # than the length of fabric between them
            d = new - pinned
            length = np.sqrt((d * d).sum(axis=0))
            new = pinned + d * np.minimum(1.0, max_reach / np.maximum(length, 1e-9))
            new[:, 0:1, :] = pinned

            v = (new - x) / dt
            x = new

            # internal friction: damp velocity differences between neighbours
            lap = np.zeros_like(v)
            dr = v[:, 1:, :] - v[:, :-1, :]
            dc = v[:, :, 1:] - v[:, :, :-1]
            lap[:, :-1, :] += dr
            lap[:, 1:, :] -= dr
            lap[:, :, :-1] += dc
            lap[:, :, 1:] -= dc
            v += 0.02 * lap
            v[:, 0, :] = 0.0
            step += 1
        out[frame] = x.transpose(1, 2, 0)
    return out
