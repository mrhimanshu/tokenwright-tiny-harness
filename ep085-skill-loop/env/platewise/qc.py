"""Plate QC."""
from .stats import zprime, cv


def qc_check(plate, layout, z_min=0.4, cv_max=20.0, ddof=0):
    """Return dict(passed, zprime, cv_neg). A plate passes if Z' >= z_min and CV(NEG) <= cv_max."""
    z = zprime(plate, layout, ddof=ddof)
    c = cv(plate, layout, "NEG", ddof=ddof)
    return dict(passed=bool(z >= z_min and c <= cv_max), zprime=z, cv_neg=c)
