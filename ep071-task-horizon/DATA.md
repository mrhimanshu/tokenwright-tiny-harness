# EP071 DATA: how many steps can Claude hold? (text-kitchen task horizon, 17 Dec 2026 ~22:05-22:40 UTC)

## Setup
- 12 objects, 8 places; 200 numbered instructions per task, generated from a seed (`world.py`). Kinds (weights): direct 10, swap 15, move-all 12, "wherever X is" 15, "back where it started" 12, "where X was right after step K" 14 (K 4-25 steps back), "everything except X" 12, "swap everything at A with everything at B" 10.
- Claude writes `step: obj>loc; obj>loc` lines. Python replays them and compares the whole kitchen with the ground truth after every step. **First wrong step = that run's horizon.** "Steps by which half the runs had failed" = the median first-error step.
- Arms: **blind** = all 200 instructions in one prompt, one answer. **sighted** = 10 at a time; each prompt has the start positions, the log of its own previous moves and the current kitchen as it really is after its own moves (a "camera"). **diary** (Haiku only) = sighted + a one-line snapshot of the whole kitchen after every previous step.
- Models: claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5, claude-fable-5-2; effort medium, adaptive thinking (default on), max_tokens 64000, streaming. Seeds 0-7 (Haiku), 0-5 (Sonnet/Opus blind), 0-3 (Fable, Sonnet sighted).

## Results (first wrong step per run; 201 = all 200 right)
| model | arm | n | perfect | first errors (sorted) | half failed by | spend |
|---|---|---|---|---|---|---|
| Haiku 5.5 | blind | 8 | 0 | 21, 35, 37, 43, 44, 61, 107, 146 | step 43 | $0.11 |
| Sonnet 5.5 | blind | 6 | 0 | 9, 23, 75, 95, 159, 160 | step 85 (75/95) | $0.69 |
| Opus 5.5 | blind | 6 | 5 | 43, 201 x5 | never | $1.23 |
| Fable 5.2 | blind | 4 | 4 | 201 x4 | never | $1.48 |
| Haiku 5.5 | sighted | 8 | 0 | 21, 60, 83, 95, 148, 167, 170, 178 | step 95 | $0.17 |
| Sonnet 5.5 | sighted | 4 | 1 | 75, 92, 99, 201 | step 95.5 | $0.97 |
| Haiku 5.5 | diary | 8 | 0 | 13, 15, 21, 21, 40, 45, 61, 73 | step 21 | $0.27 |

- Same seeds, blind -> sighted: Haiku better on 6 of 8 seeds (21->167, 37->170, 35->83, 44->95, 61->178, 146->148; worse 43->21, 107->60). Sonnet seeds 0-3: 95->201, 159->99, 75->75, 160->92 (no gain).
- Mean output tokens per blind run (mostly thinking): Haiku 27,900, Sonnet 10,700, Opus 9,500, Fable 8,500. Haiku thinks ~3x as much as Opus and still fails first.
- No run hit max_tokens (in an early pilot with max_tokens 32000, 4 of 6 Haiku runs did; raised to 64000).

## Where they broke (blind)
- First wrong step kinds over the 15 failed blind runs: "where X was right after step K" 12, "back where it started" 2 (Haiku), swap-all 1 (Sonnet step 9).
- Per-step hazard up to and including the first error, all 4 models pooled: "was" 12 wrong / 431 reached; every other kind together 3 / 2,427.
- Lookback distance didn't matter much: "was" with K under 10 steps back 5/143, 10+ steps back 7/288.
- Example: Sonnet seed 0, step 95 "Put the bowl where the towel was right after step 73." -> no move (right: bowl -> counter). Opus seed 2 step 43 "Put the bowl where the towel was right after step 34." -> stove (right: drawer).
- Sighted Sonnet: all 3 failures still "was" steps. Sighted Haiku: mixed (was 3, back 1, swap 1, except 1, swap-all 1, move-all 1; one run (seed 5) ended at step 21 on a numbering slip: it answered a batch numbered 1-11 instead of 21-30, which the grader can't map).
- Diary Haiku: swap 3 (written backwards, e.g. seed 2 step 45 "Swap the plate and the kettle" -> plate>shelf; kettle>drawer, right: plate>drawer; kettle>shelf), back 3, was 1, swap-all 1.

## Bugs found and fixed during the run (not in the numbers above)
- The first sighted runs (Sonnet x4, Haiku x3) used a parser that kept the FIRST line for each step number. Sonnet wrote scratch notes ("4: knife, sponge>tray. Tray: ...") before its final lines, so the grader (and the next batch's camera view) used the scratch line. Fixed: last line per step wins; those runs are in `results_sighted_v1_parserbug.jsonl` and excluded. Blind runs re-graded with the new parser: no change (`regrade.py`).
- Haiku sometimes numbered a batch 1-10 instead of 101-110. Fixed: if no line falls in the batch range and the numbers are 1..10, map them by position (`renumbered` field; 4 of 8 sighted and 5 of 8 diary Haiku runs needed it once or more).

## Spend
- Counted runs $4.92; pilots and discarded runs ~$1.5; one killed partial Sonnet run not logged (~$0.5). Total about $7 (over the ~$5 guideline).

## Caveats
- Text, not a robot: no perception, no motor control, no seconds. π1's chart measures physical tasks timed by human teleoperators; steps here are not their minutes.
- Our task generator, not PI's 300 prompts; 4-8 runs per cell, so step numbers are rough. Opus and Fable mostly never failed in 200 steps: their limit is unknown (past 200).
- One prompt format (object>location lines); effort medium only.
