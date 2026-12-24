"""Kinetic reads (plates with several timepoints; file times are in seconds)."""
import numpy as np
from .plate import well_index


def initial_rate(plate, well, window=None, per="s"):
    """Least-squares slope of signal vs time for one well.

    window : number of leading timepoints to use (default: all timepoints).
    per : 's' (default) or 'min' for the time unit of the slope.
    """
    n = len(plate.times) if window is None else int(window)
    r, c = well_index(well)
    t = plate.times[:n] / (60.0 if per == "min" else 1.0)
    return float(np.polyfit(t, plate.data[:n, r, c], 1)[0])


def rates(plate, layout=None, window=None, per="s"):
    """{well: initial_rate} for every well (or every SAMPLE well when a layout is given)."""
    wells = [r["well"] for r in layout.samples()] if layout is not None else plate.wells()
    return {w: initial_rate(plate, w, window, per) for w in wells}


def auc(plate, well):
    """Area under the signal curve (trapezoid, signal x seconds)."""
    r, c = well_index(well)
    return float(np.trapezoid(plate.data[:, r, c], plate.times))
