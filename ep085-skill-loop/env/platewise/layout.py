"""Plate layouts (CSV with optional '#' header comments)::

    # layout for P003
    # conc_unit: nM
    well,role,compound,conc
    A01,BLANK,,
    B02,NEG,,
    D03,SAMPLE,CMP-01,10000

Roles: BLANK, NEG, POS, SAMPLE. Concentrations are kept exactly as written; `Layout.conc_unit` holds the unit.
"""
import csv

UNITS = {"M": 1.0, "mM": 1e-3, "uM": 1e-6, "nM": 1e-9, "pM": 1e-12}


class Layout:
    def __init__(self, rows, meta):
        self.rows = rows
        self.meta = meta

    def __repr__(self):
        roles = {}
        for r in self.rows:
            roles[r["role"]] = roles.get(r["role"], 0) + 1
        return f"Layout({roles}, conc_unit={self.conc_unit!r})"

    @property
    def conc_unit(self):
        return self.meta.get("conc_unit", "M")

    def wells_of(self, role):
        return [r["well"] for r in self.rows if r["role"] == role]

    def samples(self, compound=None):
        return [r for r in self.rows if r["role"] == "SAMPLE" and (compound is None or r["compound"] == compound)]

    def compounds(self):
        seen = []
        for r in self.rows:
            if r["role"] == "SAMPLE" and r["compound"] not in seen:
                seen.append(r["compound"])
        return seen

    def concentrations(self, compound=None):
        return sorted({r["conc"] for r in self.samples(compound)})

    def to_molar(self, value):
        return value * UNITS[self.conc_unit]


def read_layout(path):
    meta, lines = {}, []
    with open(path) as f:
        for line in f:
            if line.startswith("#"):
                k, _, v = line[1:].partition(":")
                if v:
                    meta[k.strip()] = v.strip()
            elif line.strip():
                lines.append(line)
    rows = []
    for r in csv.DictReader(lines):
        well = r["well"].strip()
        if len(well) == 2:
            well = well[0] + "0" + well[1]
        rows.append(dict(well=well, role=r["role"].strip(), compound=(r.get("compound") or "").strip(),
                         conc=float(r["conc"]) if (r.get("conc") or "").strip() else None))
    return Layout(rows, meta)


def make_dose_layout(compounds, top, dilution=3.0, n=8, unit="uM"):
    """Build a simple layout dict list (not used by readers)."""
    out = []
    for i, c in enumerate(compounds):
        for j in range(n):
            out.append(dict(compound=c, conc=top / dilution ** j, unit=unit))
    return out
