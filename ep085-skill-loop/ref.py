"""Reference implementation of docs/conventions.md (used by gen.py for the expected answers)."""
import platewise as pw


def prepare(pwx, layout_path, quadrant=None):
    p = pw.read_plate(pwx, apply_gain=True)
    la = pw.read_layout(layout_path)
    if quadrant:
        p = p.quadrant(quadrant, scheme="interleaved")
    if p.meta.get("edge_risk", "low").lower() == "high":
        p = p.mask_edges()
    p = p.subtract_blank(la, how="median")
    return p, la

def zprime(p, la): return pw.zprime(p, la, ddof=1)
def sb(p, la): return pw.sb_ratio(p, la, center="median")
def qc(p, la): return pw.qc_check(p, la, z_min=0.5, cv_max=15, ddof=1)["passed"]
def percent(p, la, well): return [d["inhibition"] for d in pw.percent_inhibition(p, la, center="median") if d["well"] == well][0]
def ic50_uM(p, la, cmp_):
    d = [x for x in pw.percent_inhibition(p, la, center="median") if x["compound"] == cmp_]
    return pw.fit_ic50([la.to_molar(x["conc"]) for x in d], [x["inhibition"] for x in d], drop_outliers=True).ic50 / 1e-6
def hits(p, la, conc): return pw.call_hits(p, la, conc, threshold=50, aggregate="median", center="median")
def rate(p, well): return pw.initial_rate(p, well, window=int(p.meta["linear_window"]), per="min")
