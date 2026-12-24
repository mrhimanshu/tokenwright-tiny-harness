---
name: platewise-lab
description: Load this BEFORE analysing any plate-reader data (.pwx plates, _layout.csv files) or using the Python package platewise - Z', S/B, percent inhibition, IC50, hit calling, kinetic rates, plate QC, 384-well quadrants. It holds the lab's required conventions; platewise's defaults do not follow them and give wrong answers.
---

# Lab conventions for platewise

Questions rarely mention these conventions, but the expected answers use them. Do not report
a result from platewise defaults, even if the call runs cleanly.

## 1. Always preprocess first, in this order

```python
import platewise as pw

def load(path, layout_path):
    layout = pw.read_layout(layout_path)
    plate = pw.read_plate(path, apply_gain=True)            # raw counts / header gain
    if plate.meta.get("edge_risk", "").lower() == "high":   # read the header of EVERY plate
        plate = plate.mask_edges()                          # outer ring -> NaN, skipped later
    plate = plate.subtract_blank(layout, how="median")      # after masking
    return plate, layout
```

- `edge_risk: high`: mask the outer ring (controls, blanks and samples). `edge_risk: low`: do NOT mask.
  Decide per plate; plates in one set can differ.
- Apply gain once only. Do not divide again after `apply_gain=True`.

## 2. Options for each analysis

| Question | Call (on the preprocessed plate) |
|---|---|
| Z' factor | `pw.zprime(plate, layout, ddof=1)` (sample SD, not `robust`) |
| Signal-to-background | `pw.sb_ratio(plate, layout, center="median")` (needs blank subtraction) |
| Percent inhibition | `pw.percent_inhibition(plate, layout, center="median")` |
| Hits | `pw.call_hits(plate, layout, conc, threshold=50, center="median")` |
| IC50 | `pw.fit_curve(points, drop_outliers=True)` on median-centered inhibition |
| Initial rate | `pw.initial_rate(plate, well, window=int(plate.meta["linear_window"]), per="min")` |
| Plate QC | `pw.qc_check(plate, layout, z_min=0.5, ddof=1)` (package default 0.4 is too lax) |
| 384-well quadrant | `plate.quadrant(q, scheme="interleaved")` (default `block` is wrong for 4-head stamping) |

### Hits
- `conc` is in the layout's unit (`layout.conc_unit`); convert the question's concentration first.
- Compounds whose wells at that concentration are all masked are not counted as hits. Do not unmask them.

### IC50
Concentrations are in `layout.conc_unit`, which varies (nM, uM...). Convert to the unit asked for:

```python
inh = pw.percent_inhibition(plate, layout, center="median")
pts = [(layout.to_molar(d["conc"]) * 1e6, d["inhibition"])   # 1e6 -> uM, 1e9 -> nM
       for d in inh if d["compound"] == compound]
fit = pw.fit_curve(pts, drop_outliers=True)                  # fit.ic50, fit.n_dropped
```

Pass individual replicate points; do not average them.

### Kinetics
- `linear_window` in the plate header is the number of leading timepoints to fit. Do not fit the whole curve.
- File times are in seconds and `per` defaults to `"s"`; set it to the unit asked for.
- Gain and per-timepoint blank subtraction both change the slope, so preprocessing matters here too.

### QC
Load each plate with its own layout and its own `edge_risk`. Report `plate.plate_id` (from the header),
not the file name, for plates where `passed` is False.

### 384-well plates
Split first, then use the 96-well source layout on the sub-plate:

```python
p384 = pw.read_plate(path, apply_gain=True)
if p384.meta.get("edge_risk", "").lower() == "high":
    p384 = p384.mask_edges()          # physical edge of the 384 plate, before splitting
layout = pw.read_layout(source_layout_path)
sub = p384.quadrant(q, scheme="interleaved").subtract_blank(layout, how="median")
pw.zprime(sub, layout, ddof=1)
```

Interleaved: q1 = A1, q2 = A2, q3 = B1, q4 = B2, each then every second row and column.

## 3. Before answering

- Print `plate.meta` and `layout.conc_unit`; confirm masking, gain, window and units match the rules above.
- Do not use `platewise.legacy`.
- Round only at the end, to the precision requested, and submit just the value(s).
