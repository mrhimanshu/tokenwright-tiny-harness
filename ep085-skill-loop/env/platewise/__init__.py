"""platewise: plate-reader assay analysis toolkit.

Quick start:

    import platewise as pw
    plate = pw.read_plate("run1.pwx")
    layout = pw.read_layout("run1_layout.csv")
    pw.zprime(plate, layout)
    pw.percent_inhibition(plate, layout)
    pw.fit_ic50(conc, response)

Modules: io, plate, layout, stats, curves, kinetics, hits, qc, plotting, export, legacy.
"""
from .io import read_plate, read_plates, write_plate
from .layout import read_layout, Layout, make_dose_layout
from .plate import Plate, well_index, well_name
from .stats import zprime, ssmd, cv, sb_ratio, percent_inhibition, percent_activity, control_summary
from .curves import fit_ic50, fit_curve, Fit
from .kinetics import initial_rate, rates, auc
from .hits import call_hits
from .qc import qc_check
from . import plotting, export, legacy

__version__ = "0.9.4"
