---
name: platewise-lab
description: Load this BEFORE any analysis of this lab's plate-reader data (.pwx plates with _layout.csv files, Python package platewise) - Z' factor, signal-to-background, percent inhibition, IC50, hit counts, kinetic rates, assay QC, 384-well quadrants. The package defaults (no edge masking, gain or blank correction, mean control centers, ddof=0) give wrong answers here, even for one-line questions.
---

# platewise lab analysis

Do not call a platewise statistic straight after `read_plate`. Read the file header, preprocess, then compute with the options below. The recipes are complete: you should not need to read the package source. One script that prints the header, layout and result is usually enough.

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
- `gain_applied: yes` in `raw.meta` is written by `apply_gain=True`; it does not mean the gain was applied twice. If that line is already in the .pwx file itself, the values were corrected before saving: read with `apply_gain=False`.
- Subtract blanks only once.

## Recipes (use the prepped `plate`)

| Question | Call |
|---|---|
| % inhibition | `pw.percent_inhibition(plate, layout, center="median")`, pick the well by `d["well"]` (zero-padded, `C07`) |
| % activity | `pw.percent_activity(plate, layout, center="median")` |
| Hits | `pw.call_hits(plate, layout, conc=..., threshold=..., center="median")`, then `len()` for a count |
| Z' | `pw.zprime(plate, layout, ddof=1)` (sample SD; default is 0; not `robust`) |
| S/B | `pw.sb_ratio(plate, layout)`: keep the default mean; needs the blank-subtracted plate |
| QC | `pw.qc_check(plate, layout, z_min=0.5, ddof=1)`; fails if `passed` is False (defaults are 0.4 and 0) |
| Rate | `pw.initial_rate(plate, well, window=int(plate.meta["linear_window"]), per="min")` |
| IC50 | see below |

**Median or mean:** use median NEG/POS centers whenever wells are normalised to percent inhibition or activity. Use means for Z' and S/B. After masking only a few controls remain, so this choice can move a result by several points.

**Hits:** `conc` is in layout units, so convert first (10 uM = 10000 when `conc_unit` is nM). Keep the default mean across replicate wells. Compounds with only masked wells at that concentration are not counted, even if their unmasked values look like hits.

**Kinetics:** times are in seconds. Use the header `linear_window` (number of leading points), not the full curve, and set `per` to the unit asked for (`"s"` or `"min"`). If there is no `linear_window`, inspect the curve and state the window used.

**QC:** prep each plate with its own layout and header. Report failing `plate_id`s from the headers, not file names; answer `none` if all pass.

**IC50:** fit all replicate points of the compound with outlier rejection, then convert units:

```python
pts = [(d["conc"], d["inhibition"])
       for d in pw.percent_inhibition(plate, layout, center="median")
       if d["compound"] == compound]
fit = pw.fit_curve(pts, drop_outliers=True)           # default is False
ic50_uM = layout.to_molar(fit.ic50) * 1e6             # fit.ic50 is in layout.conc_unit
print(fit, ic50_uM)
```

Fit the individual points; do not average replicates or delete outliers by hand. Check that the IC50 lies inside the tested range.

**384-well plates stamped from 96-well sources with a 4-head pipettor:** wells are interleaved, but `quadrant()` defaults to `block`. Extract first, then prep with the 96-well layout:

```python
q = raw.quadrant(3, scheme="interleaved")
z = pw.zprime(prep(q, layout96), layout96, ddof=1)
```

Quadrants: 1 = odd rows/odd columns (A1), 2 = odd rows/even columns (A2), 3 = even rows/odd columns (B1), 4 = even rows/even columns (B2). Check that BLANK wells are uniformly low in the extracted quadrant; if not, the scheme is wrong.

## Inspecting values

- `plate.value("C07")`: one well. `plate.values(layout.wells_of("NEG"))`: a list of wells, NaN dropped. `values` is a method, not an array.
- `plate.to_frame()`: DataFrame with columns `well`, `value`.
- `plate.data`: NumPy array `[timepoint, row, col]`, also for endpoint plates (one timepoint). `plate.times` is in seconds.
- `value`, `values`, `to_frame` and the statistics use the last timepoint by default. `plate.at(i)` takes a timepoint index, not a well.
- `layout.rows`: list of dicts with `well`, `role`, `compound`, `conc`. `layout.compounds()` lists compound ids.

## How sure these conventions are

- Consistent with answers graded correct, where the alternative gives a different value: edge masking on high-risk plates, median centers for percent inhibition, `ddof=1` for Z' and QC, mean-based S/B on blank-subtracted data, interleaved stamping, header linear window, gain and blank correction for rates, outlier rejection and unit conversion for IC50.
- QC: the graded result fits any Z' cutoff between about 0.47 and 0.58 with `ddof=1`; 0.5 is the working value. The `cv_max=20` default has not been tested separately. Flag plates close to either limit.
- Median centers for hits follow from the percent inhibition rule; the graded count was the same with means.
- Untested: a 384-well plate with `edge_risk: high`. `prep` on a quadrant masks the quadrant's outer ring, not the 384-well plate's. State which you used.

If the question or a lab document states a different rule, follow it.

## Before answering

1. Print the header, `conc_unit` and the prepped result.
2. Check the requested unit and rounding; round only at the end. Keep trailing zeros when decimals are specified (`0.810`).
3. Submit only the bare value in the requested format, with no tags, units or markup. Where you can add a note, state the preprocessing and control center used.
