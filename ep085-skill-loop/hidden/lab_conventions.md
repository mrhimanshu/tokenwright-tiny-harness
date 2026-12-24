# Assay reporting conventions

Every number in a platewise assay report (and in the lab's ELN) is computed the same way. The library
functions have general-purpose defaults; the report uses the options below.

## Preprocessing (in this order)
1. Read plates with `read_plate(path, apply_gain=True)`: reported signals are gain-corrected.
2. If the header says `edge_risk: high`, mask the outer ring (`plate.mask_edges()`) before any statistic,
   normalisation, fit or rate. Masked wells are excluded everywhere.
3. Subtract background with `plate.subtract_blank(layout, how="median")`.

## Statistics
- Control centers (NEG, POS) are MEDIANS: pass `center="median"`.
- Standard deviations are SAMPLE SDs: pass `ddof=1` (Z', CV).
- Z' = `zprime(plate, layout, ddof=1)` on the preprocessed plate.
- S/B = `sb_ratio(plate, layout, center="median")` on the preprocessed (blank-subtracted) plate.
- Percent inhibition = `percent_inhibition(plate, layout, center="median")`.

## QC
A plate passes QC when Z' >= 0.5 AND CV(NEG) <= 15 % (both with ddof=1, on the preprocessed plate).
`qc_check(plate, layout, z_min=0.5, cv_max=15, ddof=1)`.

## Dose response
- Convert concentrations to molar first (`layout.to_molar`), fit
  `fit_ic50(conc_molar, inhibition, drop_outliers=True)` on every replicate point, report IC50 in uM.

## Hits
- A compound is a hit when the MEDIAN % inhibition of its replicate wells at the test concentration is >= 50:
  `call_hits(plate, layout, conc, threshold=50, aggregate="median", center="median")`.

## Kinetic reads
- Initial rate = `initial_rate(plate, well, window=<header linear_window>, per="min")` on the preprocessed plate
  (blank subtraction is per timepoint). Report per minute.

## 384-well plates
- Our 384-well plates are stamped from four 96-well plates by a 4-head pipettor, so quadrants are
  INTERLEAVED: `plate.quadrant(q, scheme="interleaved")`. Mask/blank on the 96-well quadrant plate.
