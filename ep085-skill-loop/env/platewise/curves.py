"""Dose-response curve fitting (4-parameter logistic), no scipy needed.

    y = bottom + (top - bottom) / (1 + (ic50 / x) ** hill)       y = percent inhibition

x can be in any concentration unit; the IC50 comes back in the same unit.
Replicate points are fitted as they are (not averaged).
drop_outliers: points whose residual from a first fit is more than k scaled MADs from the median residual
are dropped and the curve is refitted.
"""
import numpy as np


def _model(lx, b, t, lic, h):
    with np.errstate(over="ignore"):
        return b + (t - b) / (1 + 10 ** np.clip((lic - lx) * h, -300, 300))


def _fit(lx, y):
    best = None
    for lic0 in np.linspace(lx.min(), lx.max(), 9):
        for h0 in (0.6, 1.0, 1.6):
            p = np.array([min(y.min(), 0.0), max(y.max(), 100.0), lic0, h0], float)
            lam = 1e-2
            for _ in range(200):
                r = y - _model(lx, *p)
                J = np.empty((len(lx), 4))
                for k in range(4):
                    d = np.zeros(4); d[k] = 1e-6
                    J[:, k] = (_model(lx, *(p + d)) - _model(lx, *(p - d))) / 2e-6
                A = J.T @ J; g = J.T @ r
                step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-12), g)
                pn = p + step
                if np.sum((y - _model(lx, *pn)) ** 2) < np.sum(r ** 2):
                    p, lam = pn, lam * 0.3
                    if np.max(np.abs(step)) < 1e-10:
                        break
                else:
                    lam *= 10
            sse = float(np.sum((y - _model(lx, *p)) ** 2))
            if best is None or sse < best[0]:
                best = (sse, p)
    return best[1]


class Fit:
    def __init__(self, params, n_used, n_dropped):
        self.bottom, self.top, self.log_ic50, self.hill = (float(v) for v in params)
        self.n_used, self.n_dropped = n_used, n_dropped

    @property
    def ic50(self):
        """IC50, in the unit of the x values that were fitted."""
        return 10 ** self.log_ic50

    def __repr__(self):
        return f"Fit(ic50={self.ic50:.4g}, hill={self.hill:.3f}, bottom={self.bottom:.2f}, top={self.top:.2f}, n={self.n_used}, dropped={self.n_dropped})"


def fit_curve(points, drop_outliers=False, k=3.5):
    """points: iterable of (conc, response). Returns Fit."""
    pts = np.array([(c, y) for c, y in points if c and c > 0 and not np.isnan(y)], float)
    lx, y = np.log10(pts[:, 0]), pts[:, 1]
    p = _fit(lx, y)
    dropped = 0
    if drop_outliers:
        res = y - _model(lx, *p)
        med = np.median(res)
        mad = 1.4826 * np.median(np.abs(res - med))
        keep = np.abs(res - med) <= k * mad if mad > 0 else np.ones(len(y), bool)
        dropped = int((~keep).sum())
        if dropped:
            lx, y = lx[keep], y[keep]
            p = _fit(lx, y)
    return Fit(p, len(y), dropped)


def fit_ic50(conc, response, drop_outliers=False, k=3.5):
    """Fit a 4PL curve to arrays of concentrations and responses (% inhibition). Returns Fit (use .ic50)."""
    return fit_curve(zip(conc, response), drop_outliers=drop_outliers, k=k)
