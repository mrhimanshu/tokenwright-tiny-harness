# EP066 DATA: how many still frames does Claude need to understand a 10-second video?

Run 15 Dec 2026 06:00–07:00 UTC on the Quill cloud box. Claude API (SDK 2.x, API version 2026-10-21), default effort, max_tokens 16000, one question per call.
Raw: results.jsonl (1,614 graded answers after dedupe; first copy wins), smoke.jsonl (88 Haiku smoke calls, not counted). Full tables: analyse.out, summary.json.
Spend: $5.56 in results (+$0.05 smoke). Over the ~$5 guideline because a parallel Sonnet process and the chained sweep overlapped: 21 duplicate Sonnet calls ($0.31), deduped.

## Clips (clips.py, drawn in code, 320x240, 10 s, answer known)
- bounce (8): count floor hits (3–7). spin (8): one red spoke, 0.3–1.6 turns/s, half CW half CCW. flash (12): a coloured star for 0.3 s at a random time (8) or nothing (4).
- order (8): 4 lights (red/green/blue/yellow) switch on once each, positions shuffled. race (8): two cars; the leader naps and finishes 0.3–0.8 s before or after the steady car.
- Conditions: f1/f4/f8/f16/f32/f64 = N separate frames at t=(i+0.5)*10/N, each labelled "Frame i at t=… s". grid16 = 16 frames at 160x120 tiled 4x4 into one 640x480 image; grid64 = 64 frames at 80x60 tiled 8x8 into one 640x480; grid64L = 64 frames at 160x120 in one 1280x960.
- Haiku 5.5: 3 reps per clip (n = 132 per condition). Sonnet 5.5: 1 rep (n = 44; no grid64L). Opus 5.5: f16 and grid16 only, stopped by its $1.2 cap at 36/38 of 44.

## Accuracy (all tasks)
| condition | Haiku | Sonnet | Opus | input tokens/call |
|---|---|---|---|---|
| 1 frame | 33.3% | 22.7% | | 210 |
| 4 frames | 39.4% | 38.6% | | 593 |
| 8 frames | 45.5% | 59.1% | | 1,101 |
| 16 frames | 74.2% | 81.8% | 80.6% | 2,117 |
| 32 frames | 87.9% | 90.9% | | 4,149 |
| 64 frames | **100%** (132/132) | **100%** (44/44) | | 8,213 |
| 16-frame sheet (grid16) | 75.0% | 79.5% | 84.2% | 608 |
| 64-frame sheet 640x480 (grid64) | **96.2%** | 90.9% | | 848 |
| 64-frame sheet 1280x960 (grid64L) | 95.5% | | | 2,044 |

Per task highlights:
- bounce at 8 frames: Haiku 1/24, Sonnet 3/8; Haiku mean error 3.0 bounces. 64 frames: 24/24, 8/8.
- order at 8 frames: Sonnet 8/8, Haiku 15/24; 16 frames: all right.
- grid64 slips: Haiku race 22/24, bounce 21/24; Sonnet race 5/8, bounce 7/8 (cars ~8 px wide at 80x60).

## Wheel (aliasing / wagon-wheel effect)
- "Aliased" = the clean cases where the per-frame step is 5–175° the wrong way (the frames really show the wrong direction). 1.6 turns/s at 4/8/16 frames is a whole turn per gap (spoke looks frozen) and 180° steps are ambiguous: both left out of these counts.
- Aliased answers: Haiku 39 → 1 correct (grid16), Sonnet 13 → 0, Opus 4 → 0. Total 56 answers, 1 right.
- 24 of those 56 answers mentioned aliasing/ambiguity/"can't rule out" and still picked the frames' direction. Quote (Haiku, grid16, spin v6, wrong): "The step is well under 180°, so the rotation direction is unambiguous."
- Hero clip (spin v3, 0.7 turns/s counterclockwise, 8 frames = 45° clockwise-looking steps): Haiku 3/3 clockwise, Sonnet clockwise.

## Flash
- When the star was inside a sampled frame: caught with the right colour every time (Haiku 90/90 incl. grids, Sonnet 30/30, Opus 9/9).
- When it fell between frames: "none" every time.
- Empty clips: never named a star colour (Haiku 84/84 "none"; Sonnet 2 of its 1-frame answers on empty clips said "gray" = the always-visible grey block).

## Caveats
- Synthetic cartoons on a black background, 10 s each; real footage is messier and has motion blur (which carries direction cues a crisp drawing doesn't).
- Evenly spaced frames with timestamps; no scene-change sampling. The grader reads only the ANSWER line.
- No GPT-6.3 Astra test (no OpenAI key here): their native-video and token claims are OpenAI's numbers, not ours.
