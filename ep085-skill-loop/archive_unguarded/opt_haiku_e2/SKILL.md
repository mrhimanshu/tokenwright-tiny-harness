---
name: platewise-lab
description: Load this skill whenever a question involves plate-reader data with the platewise package or its .pwx and layout CSV files, including Z' factor, signal-to-background (S/B), percent inhibition, IC50/dose-response, kinetic initial rates, hit counts, plate QC pass/fail, or 384-well quadrant stamps. It holds this lab's conventions (edge masking, gain division, blank handling, median controls, sample SD, Z' >= 0.5 QC), which the package defaults get wrong.
---

# platewise-lab: lab conventions for platewise analyses

The package defaults do NOT match this lab's answers. Use the recipes below instead of the defaults. You do not need to read the package source; everything you need is here. Run the recipe for the question type, report the requested number at the requested rounding, and stop.

## Step 0: load every plate the same way

```python
import platewise as pw, numpy as np
p = pw.read_plate(path, apply_gain=True)     # ALWAYS divide counts by the header gain
l = pw.read_layout(layout_csv)               # l.conc_unit is the layout concentration unit (check it: nM, uM...)
if p.meta.get("edge_risk", "").lower() == "high":
    p = p.mask_edges()                       # outer ring of wells -> NaN
# edge_risk is per plate (read the header of EACH plate). low -> do NOT mask.
```

Masked wells are NaN and are skipped by platewise functions. Read single wells with `p.value(well)`, several with `p.values(wells)`.

Edge masking is decisive. On this lab's data, masking high-edge_risk plates changes the answer for Z', S/B, percent inhibition, hit counts, and QC. Do not skip it, and do not apply it to low-edge_risk plates.

## Recipes by question type

**Z' factor** (sample SD, ddof=1; the package default ddof=0 is wrong here):
`pw.zprime(p, l, ddof=1)` on the loaded (masked if high) plate.

**Signal-to-background (S/B)**: blank-subtract, then ratio of means:
```python
q = p.subtract_blank(l)                      # per-timepoint mean of BLANK wells
neg = q.values(l.wells_of("NEG")); pos = q.values(l.wells_of("POS"))
sb = neg.mean() / pos.mean()                 # mean-based, not median
```

**Percent inhibition** (median controls):
`pw.percent_inhibition(p, l, center="median")` returns 100*(NEG_med - x)/(NEG_med - POS_med) for each SAMPLE well, as a list of dicts with keys well, compound, conc, inhibition. Blank subtraction does not change percent inhibition. Pick the entry for the requested well.

**IC50 / dose-response** (4PL, outlier dropping on, replicates fitted individually):
```python
inh = pw.percent_inhibition(p, l, center="median")
pts = [(d["conc"], d["inhibition"]) for d in inh if d["compound"] == cmpd]
f = pw.fit_curve(pts, drop_outliers=True)
ic50 = f.ic50                                # in the layout's conc_unit
```
Convert to the unit the question asks for. For example, if the layout is nM and the question asks µM, divide by 1000. Round as requested.

**Kinetic initial rate** (slope per minute, linear window from the header):
```python
import platewise.kinetics as kin
p = pw.read_plate(path, apply_gain=True)
q = p.subtract_blank(l)                      # per-timepoint blank subtraction (blank drifts)
w = int(p.meta["linear_window"])             # header value, NOT all timepoints
rate = kin.initial_rate(q, well, window=w, per="min")
```
Using all timepoints, skipping the blank, or skipping the gain gives a wrong rate. Note: `linear_window` is in the header of kinetic plates; it is not always present, so check it first.

**Hit calling** (% inhibition at a concentration; threshold 50 unless the question says otherwise):
```python
hits = pw.call_hits(p, l, conc, threshold=50, center="median")   # p masked if high edge_risk
n = len(hits)
```
`conc` is in layout units. For a 10 µM question with a µM layout, pass 10.0. For a nM layout, pass 10000.0 for 10 µM. Count the returned list.

**Plate QC** (which plates fail assay QC):
For each plate, load with the rules above (mask if high), compute `pw.zprime(p, l, ddof=1)`. A plate FAILS if Z' < 0.5. This is the standard Z' acceptance threshold (Zhang et al., 1999), and it is the lab's threshold. The package default z_min=0.4 is wrong. Report the header `plate_id` values, comma-separated, or "none".

**384-well quadrant stamp** (4-head pipettor, interleaved):
```python
q3 = p.quadrant(3, scheme="interleaved")     # also 1, 2, 4
z = pw.zprime(q3, l_source, ddof=1)          # l_source = the 96-well source layout
```
The default scheme="block" is wrong for these stamps. It gives a nonsensical negative Z'. Quadrant stamps normally have edge_risk low, so don't mask. Check the header first and mask only if it says high.

## Checks before you answer
- Did you apply the gain and the edge mask for this plate (per its own header)?
- Is the ddof, the median/mean choice, and the blank subtraction right for this question type?
- Is the layout concentration unit converted to the question's unit?
- Is the rounding the one requested?
If a Z' comes out negative or wildly off, you most likely used block quadrants or forgot to mask edges.

## Submitting the answer
Submit only the plain answer: the number at the requested decimals or significant figures, a single integer for counts, or comma-separated plate IDs (or "none") for QC. Do NOT include XML/markup tags, brackets, or extra text in the submitted value. One run failed only because its submitted answer contained stray markup (`QC101-2</answer></invoke>`) even though the analysis was right. Pass the value as a clean string.

## Common mistakes seen
- Not masking edges on high-edge_risk plates (Z', S/B, hits, percent, and QC all change).
- Using ddof=0 for Z' or quadrant Z'.
- Using mean controls for percent inhibition or IC50 instead of median.
- Ignoring the header gain, the header linear_window, or the layout conc_unit.
- Forgetting outlier dropping in the IC50 fit, or fitting the mean of replicates instead of each replicate.
- Using the block quadrant scheme for 384-well stamps.
- Submitting the answer with markup or extra text around it.
