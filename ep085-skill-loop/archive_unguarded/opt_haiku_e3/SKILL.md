---
name: platewise-lab
description: Load this skill for any plate-reader assay question involving the platewise package or .pwx plate files with layout CSVs (Z' factor, signal-to-background, percent inhibition, IC50/dose-response, kinetic initial rates, hit counts, plate QC pass/fail, 384-well quadrant stamps). It gives this lab's required conventions (edge masking, gain, ddof, median controls, QC threshold) that differ from package defaults.
---

# platewise-lab: analysing this lab's plate-reader assays

Use the recipes below instead of package defaults. They reproduce the lab's reference answers. Run the recipe for the question type, report the requested number at the requested precision, and stop. If a question does not match any recipe, check the function signature with `help(pw.<name>)` before guessing.

## Step 0: load every plate the same way

```python
import platewise as pw, numpy as np
p = pw.read_plate(path, apply_gain=True)     # ALWAYS apply the header gain (idempotent; meta gets gain_applied)
l = pw.read_layout(layout_csv)               # l.conc_unit = layout concentration unit (nM, uM, ...). Check it.
if p.meta.get("edge_risk", "").lower() == "high":
    p = p.mask_edges()                       # outer ring of wells -> NaN
# edge_risk is per plate: read the header of EACH plate. low -> do NOT mask.
```

Masked wells are NaN and are skipped by platewise functions. Read single wells with `p.value(well)`, several with `p.values(wells)`.

Edge masking is decisive on high-edge_risk plates. Checked on this lab's data:
- S/B: raw 15.32 vs masked 14.88 (expected 14.88).
- Percent inhibition, well C07: raw 32.8 vs masked 14.9 (expected 14.9).
- Z' on a high-edge plate: raw 0.147 vs masked 0.81 (expected 0.81).
Always apply the mask when the header says high. Never apply it when the header says low.

## Recipes by question type

**Z' factor** (sample SD, ddof=1; the package default ddof=0 is wrong for this lab):
`pw.zprime(p, l, ddof=1)` on the loaded (masked if high) plate. Report 3 decimals.

**Signal-to-background (S/B)**: blank-subtract, then ratio of means:
```python
q = p.subtract_blank(l)                      # per-timepoint mean of BLANK wells
neg = q.values(l.wells_of("NEG")); pos = q.values(l.wells_of("POS"))
sb = np.nanmean(neg) / np.nanmean(pos)       # mean-based, not median
```

**Percent inhibition** (median controls, on the masked plate if high):
`pw.percent_inhibition(p, l, center="median")` returns a list of dicts (well, compound, conc, inhibition) for SAMPLE wells. Blank subtraction does not change percent inhibition. Pick the entry for the requested well.

**IC50 / dose-response** (4PL, outlier dropping on, each replicate fitted as its own point):
```python
inh = pw.percent_inhibition(p, l, center="median")
pts = [(d["conc"], d["inhibition"]) for d in inh if d["compound"] == cmpd]
f = pw.fit_curve(pts, drop_outliers=True)    # drop_outliers=True is required
ic50 = f.ic50                                # in the layout's conc_unit
```
Convert to the question's unit. nM to µM: divide by 1000. Round as requested. Example check: 46.3 nM gives 0.0463 µM.

**Kinetic initial rate** (slope per minute over the header window, blank-subtracted):
```python
import platewise.kinetics as kin
p = pw.read_plate(path, apply_gain=True)
if p.meta.get("edge_risk", "").lower() == "high": p = p.mask_edges()   # check for masking too
q = p.subtract_blank(l)                      # per-timepoint blank subtraction (the blank drifts)
w = int(p.meta["linear_window"])             # header value; use it, NOT all timepoints
rate = kin.initial_rate(q, well, window=w, per="min")
```
Using all timepoints, skipping the blank, or skipping the gain gives a wrong rate. Confirm that `linear_window` is in the header before using it. Expected precision is about 0.5% (checked: 873.5 vs reference 873.7).

**Hit calling** (% inhibition at a concentration; threshold 50 unless the question says otherwise):
```python
hits = pw.call_hits(p, l, conc, threshold=50, center="median")   # p masked if high edge_risk
n = len(hits)
```
`conc` is in layout units. For 10 µM on a µM layout, pass 10.0. For a nM layout, pass 10000.0. Count the returned list. Use `aggregate="mean"` (default) over replicate wells.

**Plate QC** (which plates fail assay QC):
For each plate, load it with the rules above (mask if high), then compute `pw.zprime(p, l, ddof=1)`. A plate FAILS if Z' < 0.5. This is the lab's threshold; the package default z_min=0.4 is wrong. Do not use the package `qc_check` defaults. Report the header `plate_id` values (not file names), comma-separated, or "none".
Checked on the training set: with masking and ddof=1, only the plate with Z' 0.466 fails; the others are 0.771 and 0.581 (pass) and 0.721 (low edge, pass).

**384-well quadrant stamp** (4-head pipettor, interleaved):
```python
q3 = p.quadrant(3, scheme="interleaved")     # also 1, 2, 4
z = pw.zprime(q3, l_source, ddof=1)          # l_source = the 96-well source layout
```
The default scheme="block" is wrong. It gives a nonsensical negative Z' (-12.5). Quadrant stamps are normally edge_risk low, so do not mask. Check the header and mask only if it says high.

## Checks before you answer
- Did you apply the gain and the edge mask for this plate (per its own header)?
- Are ddof, median/mean choice, blank subtraction, and outlier dropping right for this question type?
- Is the layout concentration unit converted to the question's unit?
- Is the rounding the one requested (decimals, significant figures, or integer)?
- If Z' is negative or wildly off, you most likely used block quadrants or forgot to mask edges.

## Submitting the answer
Submit only the plain value: the number at the requested decimals or significant figures, a single integer for counts, or comma-separated plate IDs (or "none") for QC. Do NOT include XML/markup tags, brackets, or extra text. One run failed only because its submitted value contained stray markup (`QC101-2</answer></invoke>`) even though the analysis was right. Pass a clean string.

## Common mistakes seen
- Not masking edges on high-edge_risk plates (Z', S/B, hits, percent, and QC all change).
- Masking low-edge_risk plates.
- Using ddof=0 for Z' or quadrant Z'.
- Using mean controls for percent inhibition or IC50 instead of median.
- Ignoring the header gain, the header linear_window, or the layout conc_unit.
- Forgetting outlier dropping in the IC50 fit, or fitting the mean of replicates instead of each replicate.
- Using the block quadrant scheme for 384-well stamps.
- Using the QC threshold 0.4 (package default) instead of Z' < 0.5.
- Submitting the answer with markup or extra text around it.
