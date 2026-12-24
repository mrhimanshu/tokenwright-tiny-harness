"""Deprecated API kept for old notebooks (platewise < 0.6). Do not use in new code."""
import warnings
import numpy as np


def zfactor(pos, neg):
    """Old Z-factor on raw value lists (mean/SD, ddof=0)."""
    warnings.warn("legacy.zfactor is deprecated; use platewise.zprime", DeprecationWarning)
    pos, neg = np.asarray(pos, float), np.asarray(neg, float)
    return float(1 - 3 * (pos.std() + neg.std()) / abs(pos.mean() - neg.mean()))


def normalise(values, neg, pos):
    """Old normalisation to percent inhibition using single control values."""
    warnings.warn("legacy.normalise is deprecated", DeprecationWarning)
    return [100 * (neg - v) / (neg - pos) for v in values]
