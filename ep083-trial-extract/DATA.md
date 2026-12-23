# EP083 lab: AI data extraction from trial reports, rebuilt layer by layer (23 Dec 2026, 22:10-22:35 UTC)

Claim tested (arXiv 2612.27714, SR Data Extraction Plugin): on 138 real studies, Claude Haiku 5.5 found 36.3% of arm-level numbers
(no value 50.4%, wrong 6.2%); Gemini 3.8 Flash 56.1%. Asking for at most two outcomes at a time cut "no value" but raised wrong values.

## Setup
- 12 synthetic two-arm RCT reports (cases.py, seeded): depression, knee osteoarthritis, type 2 diabetes, asthma (3 each).
- 7 items per report: 3 continuous (mean, SD, n per arm), 3 binary (events, total per arm), 1 outcome NOT in the report. 30 numbers per report.
- Hiding places: results text + Table 2 (primary), Table 2 only, results text only, adverse-event table only, supplementary Table S2 at the end.
- Traps: baseline values of the same measures (Table 1), week-6 interim counts next to week-12 counts, per-protocol counts, an outcome that isn't reported.
- Prompt in the plugin's style: one JSON object, every item with a verbatim quote; "not_reported" if absent. System line: "Report only what the trial report states."
- Models: claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6, API defaults. Scorer: exact match (0.5%); for SDs that must be derived from a CI/SE, within 5%.
- Ladder (each layer adds one kind of mess):
  - L0 clean text (~8k chars)
  - L1 PDF-style: tables come out one cell per line, page footers in the text, extra week-6 table + subgroup table (~17k chars)
  - L2 + review wording: items named like a review protocol ("depressive symptom severity" not "PHQ-9 score"), primary time point not named
  - L3 + derived stats: Table 2 gives mean (95% CI), Table S2 gives mean (SE), one binary outcome given only as %, the adverse event only as %
  - L4 + long report: L3 plus process evaluation, health-service table, 85 references (~38k chars)
  - L4 asked 2 at a time (4 calls per report, the paper's exploratory variant)
  - L4 + convert hint: one added sentence: "If the report gives a different statistic, convert it the standard way and add a note saying how: SD = SE x sqrt(n); SD = sqrt(n) x (upper - lower) / 3.92 from a 95% CI of a mean; events = percentage x total, rounded."
  - L4 without the "Report only what the trial report states" system line (Haiku only)

## Results (summary.txt; % of the 360 numbers per model per layer, n = 12 reports)
| Layer | Haiku 5.5 | Sonnet 5.6 | Opus 5.6 |
|---|---|---|---|
| L0 clean | 100% | 100% | 100% |
| L1 PDF-style | 100% | 100% | 100% |
| L2 review wording | 100% | 100% | 100% |
| L3 derived stats | 84.4% | 98.3% | 100% |
| L4 long + derived | 85.0% | 97.2% | 100% |
| L4, 2 at a time | 78.3% | 96.1% | 100% (n = 7) |
| L4 + convert hint | **100%** | **100%** | 100% |
| L4, no "report only" line | 93.3% | - | - |

- Every miss was a blank, never a wrong number: 0 wrong values in 7,770 scored numbers (259 runs), 0 invented values for the unreported outcome, 0 trap hits (baseline, week 6, per-protocol).
- Haiku's L4 misses: SDs that needed a CI or SE conversion (24 + 24 of 54 missing values), adverse-event counts given only as % (4), one %-only binary outcome (2). Example (t03): quote "379.0 (364.4 to 393.6)", sd: null. With the hint: sd 85.9 with the formula in a note (truth 85.9); events 7 and 3 from 5.3% and 2.2% (truth 7 and 3).
- Items fully right at L4: Haiku 45/72, Sonnet 67/72, Opus 72/72; with the hint all 72/72.
- 2 at a time made Haiku WORSE (78.3% vs 85.0%) and cost more: Haiku $0.0078 vs $0.0028 per report (2.7x), Sonnet $0.147 vs $0.051 (2.9x), Opus $0.260 vs $0.082 (3.2x). No extra wrong values (paper: more wrong values).
- Cost per long report with the hint: Haiku $0.0028, Sonnet $0.047, Opus $0.089 (Opus = 31x Haiku).
- Quotes: 1,528 of 1,544 quotes (99.0%) found in the report text after whitespace/table-pipe normalisation (paper: 96.2%, 75 of 78).
- Removing the "report only what it states" line closed about half of Haiku's gap (93.3%); the explicit convert sentence closed all of it.

## Caveats
- Made-up reports: cleaner than real PDFs (no scanned pages, numbers only in figures, multi-arm trials, cluster trials, unclear time points). Real reports are 2-5x longer.
- The paper scores against review authors' extracted values (which include their own conversions and judgement); mine have exact answers.
- One prompt family; Gemini not tested (our Gemini key has no quota). n = 12 reports per cell.
- So this does NOT show Haiku would score 100% on real trials. It shows that a large share of "no value returned" can be a missing instruction to convert, not a reading failure.
- Lab spend: $10.20 at list prices (Opus pairs alone $1.82).
