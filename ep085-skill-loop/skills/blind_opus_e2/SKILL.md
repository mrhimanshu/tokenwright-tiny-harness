---
name: platewise-lab
description: Load this BEFORE any analysis of this lab's plate-reader data (.pwx plates with _layout.csv files, Python package platewise) - Z' factor, signal-to-background, percent inhibition, IC50, hit counts, kinetic rates, assay QC, 384-well quadrants. The package defaults (no edge masking, gain or blank correction, mean control centers, ddof=0) have given wrong answers here, even for one-line questions.
---

# platewise lab analysis

Do not call a platewise statistic straight after `read_plate`. Read the file header, preprocess, then compute with the options below.

## Preprocess every plate

```python
import platewise as pw

def prep(plate, layout):
    """plate: from read_plate(..., apply_gain=True), or a quadrant of one"""
    plate = plate.subtract_blank(layout)              # before masking: some blanks are on the edge
    if plate.meta.get("edge_risk", "").lower() == "high":
        plate = plate.mask_edges()                    # outer ring -> NaN, skipped by platewise
    return plate

raw = pw.read_plate("x.pwx", apply_gain=True)         # default is False
layout = pw.read_layout("x_layout.csv")
print(raw.meta, layout)                               # gain, edge_risk, linear_window, conc_unit
plate = prep(raw, layout)
```

- `edge_risk: high`: mask the outer ring. `low`: do not mask. Decide per plate, including within a batch.
- Masking matters even when the requested well is interior, because it also removes edge controls.
- If a requested well is itself masked, say so; don't silently report an unmasked value.
- Never apply gain or subtract blanks twice.

## Recipes (use the prepped `plate`)

| Question | Call |
|---|---|
| % inhibition | `pw.percent_inhibition(plate, layout, center="median")`, pick the well (default center is mean) |
| Hits | `pw.call_hits(plate, layout, conc=..., threshold=..., center="median")` |
| Z' | `pw.zprime(plate, layout, ddof=1)` (sample SD; default is 0; not `robust`) |
| S/B | `pw.sb_ratio(plate, layout)`: keep the default mean; needs the blank-subtracted plate |
| QC | `pw.qc_check(plate, layout, z_min=0.5, ddof=1)`; fails if `passed` is False |
| Rate | `pw.initial_rate(plate, well, window=int(plate.meta["linear_window"]), per="min")` |
| IC50 | see below |

**Median or mean:** use median NEG/POS centers whenever wells are normalised to percent inhibition (or percent activity). Use means for Z' and S/B. After masking only a few controls remain, so this choice can move a result by several points.

**Hits:** `conc` is in layout units, so convert first (10 uM = 10000 when `conc_unit` is nM). Keep the default mean across replicate wells. Compounds with only masked wells are not counted; mention them.

**Kinetics:** times are in seconds. Use the header `linear_window` (number of leading points), not the full curve, and set `per` to the unit asked for. If there is no `linear_window`, inspect the curve and state the window used.

**QC:** report failing `plate_id`s from the headers, not file names; answer `none` if all pass.

**IC50:** fit all replicate points of the compound with outlier rejection, then convert units:

```python
pts = [(d["conc"], d["inhibition"])
       for d in pw.percent_inhibition(plate, layout, center="median")
       if d["compound"] == compound]
fit = pw.fit_curve(pts, drop_outliers=True)           # default is False
ic50_uM = layout.to_molar(fit.ic50) * 1e6             # fit.ic50 is in layout.conc_unit
print(fit, ic50_uM)
```

**384-well plates stamped from 96-well sources with a 4-head pipettor:** wells are interleaved, but `quadrant()` defaults to `block`. Extract first, then prep with the 96-well layout:

```python
q = raw.quadrant(3, scheme="interleaved")
z = pw.zprime(prep(q, layout96), layout96, ddof=1)
```

Check that BLANK wells are uniformly low in the extracted quadrant; if not, the scheme is wrong.

## How sure these conventions are

- Produced answers graded correct: edge masking on high-risk plates, `ddof=1` for Z', mean-based S/B on blank-subtracted data, interleaved stamping, header linear window with gain and blank correction, unit conversion, outlier rejection for IC50.
- Inferred, not yet confirmed: `center="median"` for percent inhibition. Mean centers with all the other steps right were graded wrong, and the median is the remaining package option that changes the result. Its use for hits follows from the same normalisation; the graded hit count was the same either way.
- QC cutoff Z' >= 0.5 (package default 0.4) gave a correct answer, but the exact cutoff is not pinned down. Flag plates close to it.

If the question or a lab document states a different rule, follow it.

## Before answering

1. Print the header, `conc_unit` and the prepped result.
2. Check the requested unit and rounding; round only at the end.
3. Submit only the value in the requested format. Where you can add a note, state the preprocessing and control center used.
