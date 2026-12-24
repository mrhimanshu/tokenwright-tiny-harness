"""Plate statistics. NaN (masked) wells are skipped."""
import numpy as np


def _center(v, center):
    return float(np.median(v)) if center == "median" else float(np.mean(v))


def control_summary(plate, layout, t=-1, center="mean", ddof=0):
    """{role: (center, sd, n)} for BLANK/NEG/POS."""
    out = {}
    for role in ("BLANK", "NEG", "POS"):
        v = plate.values(layout.wells_of(role), t)
        out[role] = (_center(v, center), float(v.std(ddof=ddof)), len(v))
    return out


def zprime(plate, layout, t=-1, ddof=0, robust=False):
    """Z' factor = 1 - 3 (sd_pos + sd_neg) / |mean_pos - mean_neg|.

    ddof : degrees of freedom for the standard deviations (default 0).
    robust : use median and 1.4826*MAD instead of mean and SD.
    """
    p, n = plate.values(layout.wells_of("POS"), t), plate.values(layout.wells_of("NEG"), t)
    if robust:
        mad = lambda v: 1.4826 * np.median(np.abs(v - np.median(v)))
        return float(1 - 3 * (mad(p) + mad(n)) / abs(np.median(p) - np.median(n)))
    return float(1 - 3 * (p.std(ddof=ddof) + n.std(ddof=ddof)) / abs(p.mean() - n.mean()))


def ssmd(plate, layout, t=-1):
    """Strictly standardised mean difference between NEG and POS."""
    p, n = plate.values(layout.wells_of("POS"), t), plate.values(layout.wells_of("NEG"), t)
    return float((n.mean() - p.mean()) / np.sqrt(n.var(ddof=1) + p.var(ddof=1)))


def cv(plate, layout, role, t=-1, ddof=0):
    """Coefficient of variation (%) of the wells with this role."""
    v = plate.values(layout.wells_of(role), t)
    return float(v.std(ddof=ddof) / v.mean() * 100)


def sb_ratio(plate, layout, t=-1, center="mean"):
    """Signal-to-background: center(NEG) / center(POS) of the plate as given."""
    return _center(plate.values(layout.wells_of("NEG"), t), center) / _center(plate.values(layout.wells_of("POS"), t), center)


def percent_inhibition(plate, layout, t=-1, center="mean"):
    """Percent inhibition of every SAMPLE well: 100 * (NEG - x) / (NEG - POS), NEG/POS = control centers.
    Returns a list of dicts {well, compound, conc, inhibition} (masked wells skipped)."""
    neg = _center(plate.values(layout.wells_of("NEG"), t), center)
    pos = _center(plate.values(layout.wells_of("POS"), t), center)
    out = []
    for r in layout.samples():
        x = plate.value(r["well"], t)
        if np.isnan(x):
            continue
        out.append(dict(well=r["well"], compound=r["compound"], conc=r["conc"], inhibition=100 * (neg - x) / (neg - pos)))
    return out


def percent_activity(plate, layout, t=-1, center="mean"):
    """100 - percent inhibition."""
    return [dict(d, activity=100 - d.pop("inhibition")) for d in percent_inhibition(plate, layout, t, center)]
