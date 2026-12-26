# EP088 lab: when Claude writes the physics code, does the physics hold? (26 Dec 2026, 06:05–06:35 UTC, $3.87, 45 runs)

Setup: one chat-style request per task (tasks.py), exact simulate() interface, "numpy + standard library, one module". Hidden checks with known answers (check.py, validated on ref/ solutions; a forward-Euler pendulum fails P1-P3).
Models: Haiku 5.5, Sonnet 5.6, Opus 5.6 via the API, max_tokens 32,000, no extended thinking setting. n = 3 per cell. Check runs: nice, 1 BLAS thread, 240 s limit per sim call.

## Textbook controls (plain request): 27 runs, 117/117 checks
- Pendulum (60° and 170° release, period vs the exact elliptic-integral value, amplitude after 200 s): all 9 runs exact (period error < 0.001%).
- Orbit (e = 0.44 for 100 orbits; e ≈ 0.91 close pass for ~21 orbits; energy, angular momentum, precession): all 9 runs, drift < 0.001%.
- Bouncing ball (e = 0.8 and 0.5: 5 bounce heights, impact time, never below the floor, comes to rest after 4.06 s): all 9 runs, height error ≤ 0.01%.

## The scarf (GPT-Ada's 7,488 points: 144 x 52 grid, 1 cm, 0.15 kg, top row pinned, 4 s, wind 5 m/s and 0)
Checks: S1 shape/finite/start, S2 pole fixed, S3 no edge stretched > 10% in any frame (wool barely stretches), S4 hangs still without wind (length within -3%/+10%), S5 wind blows it +x, S6 no explosion (< 30 m/s).

| setup | Haiku 5.5 | Sonnet 5.6 | Opus 5.6 |
|---|---|---|---|
| plain: fully right | 0/3 | 0/3 | 2/3 |
| plain: checks | 9/18 | 14/18 | 17/18 |
| "verify the physics first" sentence: fully right | 0/3 | 0/3 | 2/3 |
| verify: checks | 5/18 | 15/18 | 12/18 |
| cost per scarf run (avg) | 1.4¢ | 11.6¢ | 34.2¢ |

Per run (max edge stretch, wind 5 / no wind):
- Haiku plain r1: 76.4% / 60.8%; hanging still, the scarf ends 1.61 m long instead of 1.43 m (+18 cm, mean stretch 12.8%); 117 of 120 wind frames over 10%. (XPBD, 8 substeps x 8 iterations.)
- Haiku plain r2: 30.3% / 11.9%. Haiku plain r3: hit the 32,000-token limit, no code.
- Sonnet plain r1: 28.0% at the flapping tip (row 138), 59 of 120 frames over 10%; final frame mean stretch 0.1% (looks fine at the end). r3: 28.9%.
- Sonnet plain r2: crumpled into a ball around the pole and never blew out (mean x +0.6 cm vs ~66 cm for the others); one edge 19x its length (1,842%).
- Opus plain r1: 3.7% (pass), r3: 6.9% (pass), r2: 15.0% (fail). Opus: explicit mass-spring + symplectic Euler at ~12,000 steps/s.
- Verify sentence: Opus r1 blew up to NaN (both winds) and its own guard raised "Cloth simulation became unstable"; r2 3.9%, r3 3.8% (pass). Sonnet 18.5%, 11.6%, 35.1%. Haiku r1 25.2%; r2 and r3 hit 32,000 tokens with no code.
- Sim time per 4 s clip: 8–60 s on this CPU (pass runs 11–53 s).
- Reference (ours, PBD 40 substeps x 12 iterations): 2.9% max stretch, 35 s.

Raw: results.jsonl (+ pilot.jsonl = the r1 rows), files/*.py + *.conv.json, summary.txt, viz/*.npz (positions for the drawn scarves).
Caveats: our scarf model and thresholds (10% stretch); GPT-Ada drives professional simulators rather than writing a solver from scratch, so this tests "AI writes the solver", not GPT-Ada; n = 3; one prompt, no follow-up turns.
