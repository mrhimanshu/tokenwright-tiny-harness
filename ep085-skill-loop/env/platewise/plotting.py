"""Text-mode plotting helpers (no matplotlib dependency)."""
import numpy as np


def heatmap(plate, t=-1, width=7):
    """Return a text heatmap of the plate values."""
    from .plate import ROWS
    lines = ["   " + "".join(f"{c + 1:>{width}}" for c in range(plate.n_cols))]
    for r in range(plate.n_rows):
        vals = plate.data[t, r]
        lines.append(f"{ROWS[r]:>2} " + "".join(f"{'--':>{width}}" if np.isnan(v) else f"{v:>{width}.0f}" for v in vals))
    return "\n".join(lines)


def curve_ascii(fit, lo=-9, hi=-4, width=50):
    """Very small ASCII rendering of a fitted curve over log10 concentration lo..hi."""
    from .curves import _model
    xs = np.linspace(lo, hi, width)
    ys = _model(xs, fit.bottom, fit.top, fit.log_ic50, fit.hill)
    rows = []
    for level in range(100, -1, -10):
        rows.append("".join("*" if abs(y - level) < 5 else " " for y in ys))
    return "\n".join(rows)
