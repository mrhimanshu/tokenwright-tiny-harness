# EP089 DATA: can Claude time sound effects to the picture? (26 Dec 2026, 22:05-22:12 UTC)

## Setup
- 5 synthetic silent clips (scenes.py), 6 s each, 384x216, exact impact times known from the generator:
  ball (rolls off a ledge, bounces; gravity + restitution), drops (4-5 boxes on strings, cut at random times, free fall onto a table),
  walk (side-view walker; every step has its own random swing time and easing curve), hammer2 (hammer on a nail; random lift, downswing speed and easing per strike),
  lamp (wall switch flips instantly; nothing moves before it: the information-floor control).
- 3 seeds per scene, frames sampled at 2, 6 or 12 fps, each frame preceded by "t = x.xxx s". One user message, no tools, no thinking budget set, max_tokens 16k.
- Prompt: "I'm adding sound effects ... give me the exact time of every <impact>, in seconds to the millisecond. Contacts can happen between two frames, so estimate the real moment of contact" + JSON line.
- Models: Haiku 5.5, Sonnet 5.6, Opus 5.6. 5 scenes x 3 seeds x 3 fps x 3 models = 135 runs, 0 parse failures.
- Scoring: predictions matched one-to-one to true events within 250 ms (closest first). "In sync" = error between -45 ms (sound early) and +125 ms (sound late), ITU-R BT.1359-1 detectability. Missed = no prediction within 250 ms; extra = unmatched predictions.
- Baselines (no AI, only frames): snap-to-frame = sound on the first frame that shows the contact (always late); midpoint = halfway between the last frame before and the first after.
- Pilot (pilot.jsonl, 15 runs, $0.43): first walker/hammer versions moved on fixed formulas, and Opus timed them to ~2 ms, so they were replaced by the random-easing walk/hammer2 + lamp control before the sweep.

## Results (summary.txt)
IN SYNC (-45..+125 ms) % of events, by model x fps (all scenes)
  haiku-5-5   2fps  30.4% (28/92, med 109.3 ms, miss 33, extra 7) |  6fps  75.0% (69/92, med 35.2 ms, miss 7, extra 5) | 12fps  82.6% (76/92, med 14.3 ms, miss 10, extra 1)
  sonnet-5-6  2fps  59.8% (55/92, med 42.8 ms, miss 6, extra 1) |  6fps  94.6% (87/92, med 13.0 ms, miss 0, extra 1) | 12fps 100.0% (92/92, med 4.5 ms, miss 0, extra 1)
  opus-5-6    2fps  64.1% (59/92, med 46.2 ms, miss 7, extra 3) |  6fps  93.5% (86/92, med 10.8 ms, miss 0, extra 0) | 12fps 100.0% (92/92, med 1.9 ms, miss 0, extra 0)

BY SCENE (% in sync, median |error| ms)
 ball
     2fps baseline: snap-to-frame  14.3% (med 257 ms) | midpoint  38.1% (med 116 ms)
     2fps haiku-5-5   14.3% (3/21) med 80.2 ms miss 16 extra 1
     2fps sonnet-5-6 100.0% (21/21) med 3.7 ms miss 0 extra 1
     2fps opus-5-6   100.0% (21/21) med 4.4 ms miss 0 extra 0
     6fps baseline: snap-to-frame  71.4% (med 95 ms) | midpoint  90.5% (med 26 ms)
     6fps haiku-5-5   85.7% (18/21) med 16.6 ms miss 2 extra 1
     6fps sonnet-5-6 100.0% (21/21) med 1.7 ms miss 0 extra 1
     6fps opus-5-6   100.0% (21/21) med 1.8 ms miss 0 extra 0
    12fps baseline: snap-to-frame 100.0% (med 46 ms) | midpoint 100.0% (med 19 ms)
    12fps haiku-5-5   81.0% (17/21) med 11.5 ms miss 4 extra 0
    12fps sonnet-5-6 100.0% (21/21) med 1.6 ms miss 0 extra 1
    12fps opus-5-6   100.0% (21/21) med 1.7 ms miss 0 extra 0
 drops
     2fps baseline: snap-to-frame  25.0% (med 224 ms) | midpoint  50.0% (med 69 ms)
     2fps haiku-5-5   91.7% (11/12) med 54.2 ms miss 0 extra 0
     2fps sonnet-5-6 100.0% (12/12) med 25.5 ms miss 0 extra 0
     2fps opus-5-6   100.0% (12/12) med 48.5 ms miss 0 extra 0
     6fps baseline: snap-to-frame  75.0% (med 105 ms) | midpoint  91.7% (med 31 ms)
     6fps haiku-5-5  100.0% (12/12) med 2.5 ms miss 0 extra 0
     6fps sonnet-5-6 100.0% (12/12) med 2.2 ms miss 0 extra 0
     6fps opus-5-6   100.0% (12/12) med 1.6 ms miss 0 extra 0
    12fps baseline: snap-to-frame 100.0% (med 47 ms) | midpoint 100.0% (med 16 ms)
    12fps haiku-5-5  100.0% (12/12) med 4.2 ms miss 0 extra 0
    12fps sonnet-5-6 100.0% (12/12) med 1.7 ms miss 0 extra 0
    12fps opus-5-6   100.0% (12/12) med 1.1 ms miss 0 extra 0
 walk
     2fps baseline: snap-to-frame  25.9% (med 335 ms) | midpoint  33.3% (med 148 ms)
     2fps haiku-5-5   25.9% (7/27) med 147.8 ms miss 8 extra 1
     2fps sonnet-5-6  37.0% (10/27) med 109.3 ms miss 6 extra 0
     2fps opus-5-6    51.9% (14/27) med 65.5 ms miss 6 extra 2
     6fps baseline: snap-to-frame  77.8% (med 92 ms) | midpoint  66.7% (med 50 ms)
     6fps haiku-5-5   59.3% (16/27) med 49.8 ms miss 0 extra 4
     6fps sonnet-5-6  96.3% (26/27) med 33.7 ms miss 0 extra 0
     6fps opus-5-6    92.6% (25/27) med 22.0 ms miss 0 extra 0
    12fps baseline: snap-to-frame 100.0% (med 29 ms) | midpoint 100.0% (med 21 ms)
    12fps haiku-5-5   70.4% (19/27) med 17.2 ms miss 3 extra 1
    12fps sonnet-5-6 100.0% (27/27) med 8.9 ms miss 0 extra 0
    12fps opus-5-6   100.0% (27/27) med 8.7 ms miss 0 extra 0
 hammer2
     2fps baseline: snap-to-frame  12.5% (med 265 ms) | midpoint  25.0% (med 162 ms)
     2fps haiku-5-5   31.2% (5/16) med 104.8 ms miss 9 extra 5
     2fps sonnet-5-6  62.5% (10/16) med 40.1 ms miss 0 extra 0
     2fps opus-5-6    62.5% (10/16) med 53.7 ms miss 1 extra 1
     6fps baseline: snap-to-frame  87.5% (med 87 ms) | midpoint  81.2% (med 24 ms)
     6fps haiku-5-5   68.8% (11/16) med 77.6 ms miss 5 extra 0
     6fps sonnet-5-6 100.0% (16/16) med 18.8 ms miss 0 extra 0
     6fps opus-5-6   100.0% (16/16) med 21.2 ms miss 0 extra 0
    12fps baseline: snap-to-frame 100.0% (med 37 ms) | midpoint 100.0% (med 20 ms)
    12fps haiku-5-5   87.5% (14/16) med 33.2 ms miss 1 extra 0
    12fps sonnet-5-6 100.0% (16/16) med 4.6 ms miss 0 extra 0
    12fps opus-5-6   100.0% (16/16) med 0.5 ms miss 0 extra 0
 lamp
     2fps baseline: snap-to-frame  37.5% (med 165 ms) | midpoint  12.5% (med 167 ms)
     2fps haiku-5-5   12.5% (2/16) med 167.2 ms miss 0 extra 0
     2fps sonnet-5-6  12.5% (2/16) med 167.2 ms miss 0 extra 0
     2fps opus-5-6    12.5% (2/16) med 167.2 ms miss 0 extra 0
     6fps baseline: snap-to-frame  81.2% (med 80 ms) | midpoint  75.0% (med 40 ms)
     6fps haiku-5-5   75.0% (12/16) med 40.1 ms miss 0 extra 0
     6fps sonnet-5-6  75.0% (12/16) med 40.1 ms miss 0 extra 0
     6fps opus-5-6    75.0% (12/16) med 40.1 ms miss 0 extra 0
    12fps baseline: snap-to-frame 100.0% (med 42 ms) | midpoint 100.0% (med 23 ms)
    12fps haiku-5-5   87.5% (14/16) med 22.0 ms miss 2 extra 0
    12fps sonnet-5-6 100.0% (16/16) med 23.0 ms miss 0 extra 0
    12fps opus-5-6   100.0% (16/16) med 23.0 ms miss 0 extra 0

total runs 135, cost $4.138
## Highlights
- Physics motion beats the frames: ball at 2 fps, Sonnet and Opus 21/21 bounces in sync (median 3.7 / 4.4 ms) vs snap-to-frame 14% and midpoint 38%. They fit gravity arcs (Opus: "tracked the ball's centre ... fitted gravity arcs ... each bounce keeps about 75.5% of the previous speed").
- Haiku at 2 fps trusts only the frames: ball s1 answer [2.28, 3.02] for 7 bounces (1.199-3.418 s). 2 fps missed impacts: Haiku 33, Opus 7, Sonnet 6 (of 92).
- No formula (walk, hammer2) at 2 fps: Opus 52% / 62%, Sonnet 37% / 62%, Haiku 26% / 31% (baselines snap 26% / 12.5%, midpoint 33% / 25%). At 6 fps Sonnet/Opus 93-100% (median ~19-34 ms); at 12 fps 100%.
- Lamp (no motion cue): at 2 fps all 9 replies put every click exactly at the gap midpoint (identical answers across the 3 models), 2/16 in sync each; 9/9 replies said the frames can't pin the time (Opus: "these frames can't give the click times to the millisecond ... send me the full-rate frames").
- Calibration: Sonnet ball s3 2 fps warned "expect roughly ±30 ms"; its worst error was 9.2 ms.
- Overall in sync: 2 fps Haiku 30% / Sonnet 60% / Opus 64%; 6 fps 75 / 95 / 94%; 12 fps 83 / 100 / 100%.
- Spend: sweep $4.14 + pilot $0.43 = $4.57 (list prices).
