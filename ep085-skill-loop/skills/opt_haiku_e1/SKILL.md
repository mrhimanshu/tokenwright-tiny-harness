---
name: platewise-lab
description: Load this skill whenever a task asks you to analyse plate-reader data (.pwx files with a layout CSV) with the platewise package. It covers Z' factor, signal-to-background, percent inhibition, IC50 curves, kinetic initial rates, hit counts, plate QC pass/fail, and 384-well quadrant stamps. Load it before writing any analysis code, because the lab's conventions differ from platewise defaults and the defaults give wrong answers.
---

# platewise: lab conventions for plate-reader analysis

Plain `platewise` defaults do NOT reproduce this lab's reported numbers. Apply the conventions below. They were checked against the lab's own answers on the training tasks.

## 0. Always do this first
- Read the header of every .pwx file. The `#` lines hold `plate_id`, `format` (96 or 384), `gain`, `edge_risk` (high or low) and, for kinetic reads, `linear_window`.
- Read the layout CSV. Its `# conc_unit:` line gives the concentration unit (it can be nM, uM, etc.). Roles are BLANK, NEG, POS and SAMPLE.
- Use the plate's `edge_risk` header to decide on edge masking (step 1).
- Use only the `platewise` API. Don't read the package source to look for undocumented options. The options below are enough.

```python
import platewise as pw
p = pw.read_plate(pwx_path)                      # apply_gain=True only for kinetic rates (see 5)
L = pw.read_layout(layout_csv)                   # L.conc_unit, L.wells_of(role), L.samples()
if p.meta.get("edge_risk") == "high":
    p = p.mask_edges(1)                          # outer ring -> NaN; do this BEFORE any statistic
```

## 1. Edge wells (the most common miss)
If the plate header says `edge_risk: high`, call `p = p.mask_edges(1)` first. Then compute every statistic on the masked plate: Z', S/B, percent inhibition, hits, QC. Leave `edge_risk: low` plates unmasked. Without this step, Z' and hit counts are wrong.

## 2. Blank subtraction
If the layout has BLANK wells, call `pb = p.subtract_blank(L)` and use `pb` for S/B and kinetic rates. S/B is `(NEG - BLANK) / (POS - BLANK)`; it is not raw NEG/POS. Blank subtraction does not change Z' or percent inhibition, since a constant shift cancels out.

## 3. Z' factor
Use the sample standard deviation (ddof=1) with mean-based controls:
`pw.zprime(p, L, ddof=1)`. Do not use the default ddof=0 and do not use `robust=True`. Apply the edge mask first when the plate is high-risk.
- Validation: on a high-risk plate with edge masking, ddof=1 gives 0.810 where ddof=0 gives 0.836 and the unmasked value is 0.147.

## 4. Signal-to-background and percent inhibition
- S/B: `pw.sb_ratio(pb, L, center="median")`, computed on the masked, blank-subtracted plate. Report to the requested decimals. Median and mean agree to about 0.1% here.
- Percent inhibition: `pw.percent_inhibition(p, L, center="median")`. Use the median of the NEG and POS controls. Control wells can contain an outlier (one NEG well was about 95k against a typical 85k), and the mean is pulled by it; on one checked case the mean gave 16.9 and the median gave 14.9, which matches the lab's answer.
- Percent inhibition of each sample is `100 * (NEG - x) / (NEG - POS)`. Read a specific well from the returned dicts, e.g. by `d["well"] == "C07"`.

## 5. Kinetic initial rate
This needs three steps together:
1. `p = pw.read_plate(path, apply_gain=True)`: divide counts by the header `gain`.
2. Blank-subtract: `p = p.subtract_blank(L)`.
3. Fit only the first `linear_window` timepoints (from the header), with per-minute units: `pw.kinetics.initial_rate(p, well, window=linear_window, per="min")`.
Dropping any one of these gives a wrong rate (for example, 1350 instead of 873.7). Report in the unit the question asks for.

## 6. IC50 (4-parameter logistic)
- Get the percent inhibition of each sample with the controls from step 4. Keep the replicate points as they are.
- Fit with outlier rejection: `pw.fit_ic50(conc, inh, drop_outliers=True)`. Without it the answer is about 26% high (58.3 vs 46.3 nM).
- Convert the unit. If the layout unit is nM and the question asks for micromolar, divide the IC50 by 1000. Use `f.ic50` for the value in the layout unit.
- Validation: nM layout, dose-response plate, gives 46.3 nM = 0.0463 uM.

## 7. Hit calling
`pw.hits.call_hits(p, L, conc, threshold=50)`, with `p` edge-masked when the plate is high-risk. Give `conc` in the layout's unit (for example 10 for a 10 uM question on a uM layout). Count the returned compounds. The default mean aggregation is correct here. Edge masking changed the count from 8 to 6, which matched the lab's answer.

## 8. Plate QC (pass/fail)
For each plate: read it, apply edge masking if high-risk, then compute `z = pw.zprime(p, L, ddof=1)`. A plate FAILS if `z < 0.5`. Check the CV of NEG as well, but it did not decide the outcome here. Do not use `pw.qc_check`, because its defaults (Z' ≥ 0.4, ddof=0) give the wrong set. Report `plate_id` values from the file headers, not file names. Use `none` if no plate fails.
- Validation: four plates, the edge-masked ddof=1 Z' values were 0.77, 0.47, 0.91 and 0.58, so only the one at 0.47 fails.

## 9. 384-well quadrant stamps
If the plate is 384-well and was stamped from four 96-well sources with a 4-head pipettor, the quadrants are interleaved, not blocks. Use `p.quadrant(q, scheme="interleaved")`. The block scheme gives negative, meaningless Z' values. Then apply the standard 96-well analysis to the sub-plate with the source layout, using ddof=1 and the edge rule from the 384 header's `edge_risk`.
- Validation: quadrant 3 with interleaved gives Z' = 0.622 (ddof=1), matching the lab.

## 10. Answering
- Give exactly the requested format: the number of decimals, an integer count, a comma-separated list of ids, or `none`.
- Round only at the end, from unrounded intermediate values.
- Don't submit a value with no check. Recompute the main number once with the conventions above before submitting.
