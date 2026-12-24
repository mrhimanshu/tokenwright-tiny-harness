---
name: platewise-lab
description: Load this BEFORE analysing any plate-reader data (.pwx plates, *_layout.csv) or using the Python package platewise - Z' factor, signal-to-background, percent inhibition, IC50, hit calling, kinetic rates, plate QC, 384-well quadrants. It gives this lab's required conventions; the package defaults (edges, ddof, centers, blank, gain, QC limits) give wrong answers here.
---

# platewise: lab conventions

platewise runs without errors on its defaults, but the defaults are not this lab's method. Set the options below explicitly, even when the question does not mention them.

## Always start like this

```python
import platewise as pw

def load(pwx, layout_csv):
    p = pw.read_plate(pwx, apply_gain=True)        # default leaves raw counts
    l = pw.read_layout(layout_csv)
    if p.meta.get("edge_risk", "").lower() == "high":
        p = p.mask_edges()                         # outer ring -> NaN, skipped everywhere
    return p, l

p, l = load("plate.pwx", "plate_layout.csv")
print(p.meta, l, l.conc_unit)                      # read the header every time
```

- **Edges:** mask only if the header says `edge_risk: high`. With `low`, keep all wells. Decide per plate.
- **Order:** gain, then edge mask, then blank subtraction (so only unmasked BLANK wells count).
- Gain cancels in ratios (Z', S/B, % inhibition) but changes anything in signal units, such as rates.

## Recipes (p, l from `load`)

| Quantity | Call |
|---|---|
| Z' | `pw.zprime(p, l, ddof=1)` (sample SD, not robust) |
| Signal-to-background | `pw.sb_ratio(p.subtract_blank(l, how="median"), l, center="median")` |
| % inhibition | `pw.percent_inhibition(p, l, center="median")` |
| Initial rate | see below |
| IC50 | see below |
| Hits | see below |
| QC | `pw.qc_check(p, l, z_min=0.5, cv_max=15, ddof=1)` |

**Kinetics:** subtract the blank, use only the header's `linear_window` leading timepoints, and match the requested time unit (default is per second):
```python
b = p.subtract_blank(l, how="median")
w = p.meta.get("linear_window")
rate = pw.initial_rate(b, "C05", window=int(w) if w else None, per="min")
```

**IC50:** drop outliers and convert units. The fit returns the layout's unit, which may be nM while the question asks for uM:
```python
pts = [(d["conc"], d["inhibition"]) for d in pw.percent_inhibition(p, l, center="median")
       if d["compound"] == compound]
fit = pw.fit_curve(pts, drop_outliers=True)
ic50_uM = l.to_molar(fit.ic50) * 1e6               # 1e9 for nM
```

**Hits:** `conc` must be in layout units, so convert the question's concentration:
```python
conc = 10e-6 / l.to_molar(1)                       # 10 uM in layout units
hits = pw.call_hits(p, l, conc=conc, threshold=50, aggregate="median", center="median")
```
Compounds whose wells are all edge-masked are not hits; do not restore their wells to count them.

**QC:** run `load` on each plate separately, then `qc_check` as in the table. A plate fails if `passed` is False. Report the header `plate_id`, not the file name. Do not use the package limits (Z' 0.4, CV 20%).

**384-well plates stamped from 96-well plates (4-head pipettor):** the quadrants are interleaved, while the package default is `block`:
```python
q = p.quadrant(3, scheme="interleaved")            # q1=A1, q2=A2, q3=B1, q4=B2 corner wells
pw.zprime(q, l, ddof=1)                            # l = the 96-well source layout
```
Apply gain and any edge mask to the 384-well plate BEFORE taking the quadrant, as `load` does. Never mask the edges of the extracted 96-well quadrant.

## Before answering

- Did you check `edge_risk`, `gain`, `linear_window` and `conc_unit`?
- If the default-option result differs from the recipe result, submit the recipe result.
- Do not use `platewise.legacy`.
- Round only at the end, to the requested precision, and submit only the value or list asked for.

## How firm these rules are

Checked against known lab answers: edge masking, `ddof=1`, median control centers for % inhibition, gain, median blank, `linear_window`, outlier removal, interleaved quadrants.

Less certain: the exact QC limits (known results only show the Z' cutoff lies between about 0.47 and 0.58), median aggregation of replicate wells in hit calling, and masking a high-risk 384-well plate before splitting. If a question or data file states its own rule, follow that.
