"""Hit calling."""
import numpy as np
from .stats import percent_inhibition


def call_hits(plate, layout, conc, threshold=50.0, aggregate="mean", center="mean"):
    """Compounds whose aggregated % inhibition at concentration `conc` (layout units) is >= threshold.

    aggregate : how replicate wells are combined, 'mean' (default), 'median', 'min' or 'max'.
    Returns a sorted list of compound ids."""
    f = {"mean": np.mean, "median": np.median, "min": np.min, "max": np.max}[aggregate]
    inh = percent_inhibition(plate, layout, center=center)
    out = []
    for cmp_ in layout.compounds():
        v = [d["inhibition"] for d in inh if d["compound"] == cmp_ and abs(d["conc"] - conc) <= 1e-6 * abs(conc)]
        if v and f(v) >= threshold:
            out.append(cmp_)
    return sorted(out)
