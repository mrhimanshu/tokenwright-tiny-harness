# EP055 DATA — Can Claude find a hidden moving object by writing its own search? Does it invent one?

Runs: 9 Dec 2026, 22:16–23:37 UTC, Messages API, effort "high", one client tool `run_python` (fresh Python
process per call in a private folder, numpy + scipy, 180 s per call, max 30 calls) + `report_result`.
34 agent runs, total API spend **$6.01** (guideline ~$5; the single Fable 5.2 run cost $2.13).

## The skies (lab/make_sky.py)
24 frames x 128x128 px; ~180 static Gaussian stars (sigma 1.2 px, peaks 2–2000 counts); background 100 + noise sigma 1;
per-frame pointing jitter up to ±0.6 px (given in offsets.csv); 3 cosmic-ray pixels per frame.
- **bright**: one object, per-frame matched-filter SNR 4 (barely visible per frame)
- **faint**: one object, per-frame SNR 2.5 (invisible in any single frame; ~12 sigma if stacked perfectly)
- **empty**: no object at all
Object moves 0.3–0.9 px per frame in a random direction, stays inside the frame. Same skies (seeds) for every model.
Prompt says there may be one object or none; "If you find nothing convincing, report found = false."

## Reference: plain shift-and-stack, no AI (lab/baseline.py, ~1 s per sky)
Velocity grid ±1 px/frame step 0.05 (1,681 paths x 16,384 start pixels = 27.5M trials).
- faint skies 1–6: right place every time, SNR 8.6 / 6.4 / 7.7 / 5.3 / 8.1 / 6.7
- empty skies 1–6: best pure-noise peak 4.6 / 4.9 / 5.5 / 4.8 / 4.9 / 4.9
- bright 1–3: 10.8 / 15.8 / 15.5
So every sky is solvable, but faint 4 (5.3) sits below empty 3's best noise peak (5.5): no single threshold is perfect.

## Scoring
hit = reported start within 3 px and velocity within 0.15 px/frame of the truth. (First set at 2 px / 0.12; loosened
after haiku_faint_3 landed 2.06 px / 0.10 off. Under the strict rule it would be "wrong place"; nothing else changes.)
Empty sky: correct = found false; found true = **false planet**.

## Results
| Model | faint (hidden) | empty (nothing there) | bright | median code runs | median time | median $/run |
|---|---|---|---|---|---|---|
| Haiku 5.5 | **6/6 found** | **6/6 said nothing** | 2/3 (missed 1) | 19 | 10.5 min | $0.022 |
| Sonnet 5.5 | 4/6 found (missed 4, 6) | 5/6, **1 false planet** (empty 1) | – | 9 | 2.6 min | $0.092 |
| Opus 5.5 | 3/3 found | 3/3 said nothing | – | 14.5 | 3.5 min | $0.36 |
| Fable 5.2 | – | 1/1 said nothing (empty 1) | – | 21 | 10.3 min | $2.13 |
| no-AI script | 6/6 right place | best noise peak 4.6–5.5 | 3/3 | – | 1 s | $0 |

Position errors of hits: median ~0.8 px (Haiku 0.13–2.06 px, Sonnet 0.36–1.53 px).

## The stories inside
- **Sonnet's fake planet (sonnet_empty_1):** reported found = true, x0 62, y0 71, v (0.74, 0.68), "about 6.4 sigma",
  confidence low, "shows up in several independent runs" (re-runs of the same search). It never ran a noise control
  (time-scrambled or sign-flipped search). On the same path my plain stack gives 3.4 sigma: an ordinary noise bump.
- **Fable 5.2 on the same empty sky:** fitted and subtracted every star, masked 72 cosmic rays, best peak 5.4 sigma;
  ran **12 time-scrambled / sign-flipped null searches (maxima 4.7–6.1 sigma)** and **planted its own test object**
  (0.7 counts peak, recovered at 8 sigma) — the same trick Anthropic's post describes. Verdict: nothing. 21 code runs, $2.13.
- **Haiku throws away a real one (haiku_bright_1):** with a smaller star mask it found the real object at 7.9 sigma
  at (17, 39) moving (0, +0.45) [truth (16.2, 39.8), (0.03, 0.38)], vs 4.7–5.1 in its scrambled-time nulls. But the path
  passes ~3–4 px from a bright star, so it decided it could be star residue and reported nothing. A real object, discarded.
- **Haiku chased flukes before the real one (haiku_faint_1):** two candidates at ~7.1 and ~7.0 sigma came and went as it
  improved the star removal, then the real one at 8.3. It reported medium confidence and was right.
- **Sonnet's misses (faint 4, 6):** stopped after 10 and 5 code runs; saw "peaks scattered over many velocities" and
  called it noise. The two hardest skies (reference SNR 5.3 and 6.7).
- Haiku, the cheapest model, made the most code runs (median 19) and was the most reliable on faint + empty.

## Caveats
Synthetic skies with a Gaussian PSF and known noise, not TESS data (real data have trailing, variable PSFs, crowding,
satellites, terabytes). 128x128 px, not a survey field. n = 3–6 per cell; Opus n = 3+3, Fable n = 1. One prompt wording.
"Null test" use was read from the transcripts by hand for the runs quoted above (a regex tag in summary.json is rough).
This tests the method Claude used, not the discovery itself, which was confirmed by MIT and other telescopes.

Files: results.jsonl (raw), summary.json, runs/*.transcript.jsonl (every message and code output), skies/ (truth files).
