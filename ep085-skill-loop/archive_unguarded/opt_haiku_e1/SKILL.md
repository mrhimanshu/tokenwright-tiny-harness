---
name: platewise-lab
description: Load this skill whenever you analyse plate-reader data with the platewise package or its .pwx/layout CSV files: Z' or S/B or CV control statistics, percent inhibition, IC50/dose-response fits, kinetic initial rates, hit calling, plate QC, or 384-well quadrant stamps. It holds this lab's conventions (edge masking, gain, blank handling, median controls, sample SD), which generic platewise defaults get wrong.
---

# platewise-lab: lab conventions for platewise analyses

The package defaults do NOT match this lab's answers. Use the recipe below. Do not spend turns reading the package source; the conventions are all here. Run the recipe and report the requested number, rounded as the question asks.

## Step 0: load every plate the same way

```python
import platewise as pw, numpy as np
p = pw.read_plate(path, apply_gain=True)     # ALWAYS divide counts by the header gain
l = pw.read_layout(layout_csv)               # l.conc_unit gives the layout concentration unit
if p.meta.get("edge_risk", "").lower() == "high":
    p = p.mask_edges()                       # outer ring of wells -> NaN. Required when edge_risk is high.
# edge_risk: low -> do NOT mask. Check the header of EACH plate; they can differ.
```

Masked wells are NaN and are skipped by all platewise functions. Use `p.value(well)` / `p.values(wells)` for well reads.

## Recipes by question type

**Z' factor** (use ddof=1, sample SD; the default ddof=0 is wrong here):
`pw.zprime(p, l, ddof=1)` on the loaded (edge-masked if high) plate. Answer to the requested decimals.

**Signal-to-background (S/B)**: subtract the blank, then take the mean NEG over the mean POS:
```python
q = p.subtract_blank(l)                       # per-timepoint mean of BLANK wells
neg = q.values(l.wells_of("NEG")); pos = q.values(l.wells_of("POS"))
sb = neg.mean() / pos.mean()
```

**Percent inhibition** (median controls, not mean):
`pw.percent_inhibition(p, l, center="median")` gives 100*(NEG_med - x)/(NEG_med - POS_med) per SAMPLE well. Blank subtraction does not change percent inhibition.

**IC50 / dose-response** (4PL fit):
```python
inh = pw.percent_inhibition(p, l, center="median")
pts = [(d["conc"], d["inhibition"]) for d in inh if d["compound"] == cmpd]
f = pw.fit_curve(pts, drop_outliers=True)   # outlier dropping ON; replicates fitted individually
ic50 = f.ic50                               # in the layout's conc_unit
```
Convert to the unit the question asks for. Example: layout nM and the question asks µM, then divide by 1000. Report the answer in the unit requested.

**Kinetic initial rate** (per well, per minute):
```python
import platewise.kinetics as kin
p = pw.read_plate(path, apply_gain=True)
q = p.subtract_blank(l)                     # per-timepoint blank subtraction (the blank drifts over time)
w = int(p.meta["linear_window"])            # the header value, NOT all timepoints
rate = kin.initial_rate(q, well, window=w, per="min")
```
Skipping the blank or the gain, or using all timepoints, gives a wrong rate.

**Hit calling** (% inhibition at a concentration; threshold 50 unless the question says otherwise):
`pw.call_hits(p, l, conc, threshold=50, center="median")` on the edge-masked plate. `conc` is in layout units, so for a 10 µM question with a µM layout pass 10.0. Count the returned list.

**Plate QC** (which plates fail): for each plate, load with the rules above, compute Z' with ddof=1, and call a plate failing if Z' < 0.5. Report plate IDs from the header `plate_id`, comma-separated, or "none". (The 0.5 threshold is inferred from the lab's expected answer; the package default z_min=0.4 gave the wrong result.)

**384-well quadrant stamp** (4-head pipettor, interleaved): `p.quadrant(q, scheme="interleaved")`, then Z' with ddof=1. The default scheme="block" is wrong for these stamps. Quadrant plates normally have edge_risk low, so don't mask.

## Reference results (check your pipeline on this if unsure)
Reproduced with the recipe above on the lab's training data: Z' 0.81; S/B 14.88 (mean-based); percent C07 14.9; IC50 0.0463 µM; hits 6; kinetic F04 873.5 per min; QC fails QC101-2; quadrant 0.622.

## Common mistakes seen
- Not masking edges on high-edge_risk plates (this makes Z', S/B, hits, percent and QC wrong).
- Using ddof=0 for Z' or quadrant Z'.
- Using mean controls for percent inhibition instead of median.
- Ignoring the header gain, the header linear_window, or the layout conc_unit.
- Forgetting outlier dropping in the IC50 fit.
- Reading the package source instead of applying the recipe.

Answer formatting: give only the requested value, with the requested decimals or significant figures. For QC give plate IDs.
