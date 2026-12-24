---
name: platewise-lab
description: Use when analysing plate-reader data with the platewise Python package, i.e. any question about .pwx plate files or their layout CSVs, including Z' factor, QC pass/fail, CV, S/B, percent inhibition, IC50 or dose-response fits, hit calling, kinetic rates, and 96- or 384-well plates. Covers the defaults and silent failure modes that give plausible but wrong numbers.
---

# Plate analysis with platewise

platewise (0.9.4) rarely raises errors or warnings. It ignores most header metadata, and wrong settings usually return a believable number. Read the file headers first, choose options deliberately, and report the choices that affect the answer.

## 1. Look at the files first

```bash
grep -nE '^(#|@t)' run1.pwx
head -20 run1_layout.csv
```

```python
import numpy as np
import platewise as pw

plate = pw.read_plate("run1.pwx")
layout = pw.read_layout("run1_layout.csv")
print(plate, plate.meta, plate.times)
print(layout, layout.meta, layout.concentrations())
print(pw.control_summary(plate, layout, ddof=1))   # {role: (center, sd, n)}
print(pw.plotting.heatmap(plate))
```

Read the raw comments too: layout comment lines without a colon are not kept in `layout.meta`.

| Header or property | What platewise does | What you need to do |
|---|---|---|
| `gain` | Ignored unless `apply_gain=True` | See section 2 |
| `edge_risk` | Ignored | If edges are flagged, use `mask_edges()` |
| `linear_window` | Ignored | Turn it into a `window` for rates |
| `format`, 16 rows | No automatic splitting | Work out the quadrant scheme |
| Several timepoints | Statistics use the **last** read (`t=-1`) | Choose the timepoint, or analyse rates |
| `conc_unit` in layout | Stored but never applied; **missing means "M"** | Convert explicitly; question a missing unit |

Interpret header values from what they say. If the meaning is unclear (for example, whether a window is in seconds or reads), state your assumption.

## 2. Preprocessing: what matters for which result

| Result | Gain correction | Blank subtraction |
|---|---|---|
| Z', SSMD, % inhibition, IC50, hits | No effect | No effect |
| S/B | No effect | **Changes it** |
| CV, and so `qc_check` | No effect | **Changes it** |
| Rates, AUC, absolute signal | **Changes it** | Changes AUC and signal; changes rates if the blank drifts |

- For rates or signals compared across plates or gains, use `pw.read_plate(path, apply_gain=True)`. Check that `gain` is in the header: a missing gain is silently treated as 1.
- `subtract_blank`, `mask_edges`, `mask_wells`, `quadrant` and `at` return **copies**. Assign the result.
- **Subtract blanks before masking edges.** Blanks are often in edge wells; if all are masked first, the whole plate becomes NaN.

```python
p = plate.subtract_blank(layout)   # only if the metric needs it
p = p.mask_edges()                 # only if edges should be excluded
print(pw.control_summary(p, layout, ddof=1))   # confirm controls remain
```

If masking removes every NEG or POS well, results become NaN, `qc_check` returns `passed=False`, and `call_hits` returns `[]`. That means the analysis is invalid, not that the plate failed or had no hits.

When you mask edges, say so. If it changes the conclusion, give the unmasked result as well.

## 3. Z' and QC

```python
z = pw.zprime(p, layout, ddof=1)
qc = pw.qc_check(p, layout, z_min=0.4, cv_max=20.0, ddof=1)
```

- The default is `ddof=0` (population SD), which makes Z' look better, especially with few controls. Prefer `ddof=1` for replicate wells unless the lab's procedure says otherwise. `ssmd` always uses `ddof=1`.
- `qc_check` defaults to Z' >= 0.4 and NEG CV <= 20%. Many labs use Z' >= 0.5. Use the lab's criteria if given; otherwise state the thresholds used.
- Report Z', NEG CV and thresholds, not just pass/fail. If the verdict depends on `ddof`, masking or blank subtraction, say so.
- `robust=True` uses median and MAD. Use it when requested or as a labelled outlier check, not to rescue a failing plate.

## 4. Signal-to-background

`pw.sb_ratio` is NEG / POS on the plate **as given**. It does not subtract blanks, and it does not use BLANK wells as the background.

If the definition isn't specified, report the blank-subtracted and raw ratios, clearly labelled. If the user means NEG / BLANK, calculate it from `control_summary` on the unsubtracted plate.

## 5. Percent inhibition and IC50

`percent_inhibition` assumes NEG is 0% inhibition and POS is 100%. Check that the lab uses the roles that way. It returns one record per unmasked SAMPLE well.

```python
inh = pw.percent_inhibition(p, layout)
for cmpd in layout.compounds():
    pts = [(d["conc"], d["inhibition"]) for d in inh if d["compound"] == cmpd]
    fit = pw.fit_curve(pts)
    ic50_nM = layout.to_molar(fit.ic50) * 1e9
    concs = [c for c, _ in pts if c]
    in_range = min(concs) <= fit.ic50 <= max(concs)
    print(cmpd, fit, f"{ic50_nM:.4g} nM", "in range:", in_range)
```

- Fit **percent inhibition**, not raw counts or percent activity.
- `fit.ic50` is in the layout's concentration unit. Always report a unit.
- The fit is unconstrained and always returns a number. Check that the IC50 is within the tested range, that top, bottom and hill are plausible, and that the data show both plateaus. Otherwise report it as poorly defined, or as > or < the tested range where the data support that.
- `fit.ic50` is the midpoint between the fitted top and bottom. It is not the 50% inhibition crossing unless the plateaus are near 0 and 100.
- Outliers are kept by default. Inspect the replicates; if one is clearly aberrant, refit with `drop_outliers=True`, then report `n_dropped` and both IC50s.
- Zero concentrations are silently excluded.
- `plotting.curve_ascii` defaults to log10 molar (-9 to -4). For fits in other units, set `lo` and `hi`.

## 6. Hits

```python
conc = 10000   # in layout.conc_unit
assert any(np.isclose(conc, c, rtol=1e-6, atol=0)
           for c in {r["conc"] for r in layout.samples() if r["conc"] is not None})
hits = pw.call_hits(p, layout, conc=conc, threshold=50.0, aggregate="mean")
```

- `conc` must be in **layout units**. For 10 uM in an nM layout, pass `10000`. A mismatch silently returns `[]`.
- The defaults are mean of replicates and >= 50%. A single outlier can flip a mean, so check replicate values near the threshold and mention any hit that depends on the aggregation method.
- Compounds whose wells are all masked are silently left out. List them as untested, not inactive.
- `call_hits` always uses the last read. For another timepoint, pass `p.at(i)`.

## 7. Kinetics

```python
kp = pw.read_plate("kin.pwx", apply_gain=True)
end_s = 300                                # example: take from linear_window or the curve
n = int((kp.times <= end_s).sum())
rate = pw.initial_rate(kp, "B05", window=n, per="min")
```

- `window` is a **number of leading reads**, not seconds. The default uses every read, which underestimates the initial rate if the curve plateaus.
- Use `linear_window` when present; otherwise inspect the progress curves and state the window chosen. If it doesn't start at the first read, fit that slice with `np.polyfit`.
- File times are in seconds and slopes default to **per second**. Use `per="min"` for per-minute rates.
- Subtract blanks per timepoint if the blank drifts.
- `rates(plate, layout)` covers SAMPLE wells only. Call `initial_rate` for controls.
- Skip masked wells: NaN can make the fit fail or return NaN.
- `percent_inhibition`, `zprime` and `call_hits` use a single read's signal, not rates. For rate-based inhibition, calculate control and sample rates, then apply `100 * (NEG - x) / (NEG - POS)`.
- `auc` needs NumPy 2.0 or later (`np.trapezoid`).

## 8. 384-well plates

If the layout uses full 384-well names (up to P24), analyse the plate whole. Use `quadrant` only when each sub-plate has a 96-well layout (A01 to H12).

```python
q1 = plate.quadrant(1, scheme="interleaved")
```

- The default is `scheme="block"`. Plates stamped from four 96-well plates are often **interleaved**. Check the header, layout notes or user's description.
- If the scheme isn't documented, compare control separation under both. The right one should put NEG, POS and BLANK where the layout expects them. Report the inference, or ask if it remains ambiguous.
- Mask edges on the **384-well plate before** taking quadrants. A quadrant's outer wells aren't all physical edge wells.

## 9. Other traps

- `read_plates` keys by `plate_id`, so duplicate or missing IDs silently overwrite each other. Compare `len(result)` with the number of files.
- `write_plate` rounds to whole numbers by default. Use `fmt="{:.6g}"` for processed data. Don't reread a gain-corrected file with `apply_gain=True`, or gain is applied twice.
- Don't use `platewise.legacy`.
- Never overwrite the raw `.pwx` files.

## 10. Reporting

Give the answer first, with units, then the choices that affect it: gain, blank, masking, timepoint or window, `ddof`, thresholds, aggregation, quadrant scheme and dropped points. Omit those that don't apply. Flag anything you assumed because the files or request didn't say.