# EP070 lab: typed vs spoken (speech-to-text) coding requests, 17 Dec 2026 06:05-06:58 UTC

## Setup
- 12 small Python functions (tasks.py), each with a typed spec + reference solution + hidden tests mapped 1:1 to the written rules (references pass 100%).
- Spoken versions written by Claude Sonnet 5.5 (make_spoken.py): "dictated" (careful, read aloud from notes) and "ramble" (thinking out loud, fillers, one self-correction). A second Sonnet call checked each kept every rule: 24/24 KEPT on the first try.
- Spoken by Soniox TTS (voice Juliet, 16 kHz) and transcribed by faster-whisper large-v3-turbo ("turbo") and base.en (speak.py). Clean synthetic audio: no accent, no noise. Not Anthropic's own speech recognizer.
- Arms: typed / dictated_turbo / dictated_base / ramble_turbo / ramble_base / ramble_hint (= ramble_turbo + "[This request was dictated by voice... function names I say are snake_case... turn spoken symbols back into characters]").
- Models: Claude Haiku 5.5 x5, Sonnet 5.5 x3, Opus 5.5 x2 per task per arm. Single reply, code in one block, default effort. 720 runs, $3.17 total (incl. ~$0.10 spoken-text generation).
- Scoring (grade.py): strict = exact function name from the spec + all hidden tests; lenient = closest-named function passes all tests.

## Results (strict / lenient, % of runs)
| arm | Haiku 5.5 (n=60) | Sonnet 5.5 (n=36) | Opus 5.5 (n=24) |
|---|---|---|---|
| typed | 98 / 98 | 100 / 100 | 100 / 100 |
| dictated, turbo | 50 / 100 | 92 / 100 | 100 / 100 |
| dictated, base.en | 40 / 92 | 67 / 92 | 100 / 100 |
| ramble, turbo | 73 / 92 | 78 / 94 | 92 / 100 |
| ramble, base.en | 67 / 92 | 75 / 100 | 92 / 100 |
| ramble + hint | 80 / 97 | 100 / 100 | 100 / 100 |

- All spoken arms pooled (no hint): Haiku 138/240 = 57.5% strict, Sonnet 112/144 = 78%, Opus 92/96 = 96%. Typed: 119/120 = 99%.
- Most failures are the NAME, not the logic: of 480 spoken runs (no hint), 138 failed strict, and 118 of those 138 passed every hidden test under another name (lenient 92-100%). 20 runs really behaved differently: 18 from the transcript (slugify "UNTITLED" 8, parse_duration uppercase units 10) and 2 from the ordinary format_bytes off-by-one bug (also seen once typed).

## What broke
- **"Luhn" -> "loon"**: both speech models wrote "loon checksum", "loon underscore valid". Haiku and Sonnet named it loon_valid in every spoken arm (35 runs) and Haiku even with the hint; Opus wrote luhn_valid every time (it recognised the algorithm); Sonnet with the hint fixed it 3/3.
- **"underscore" said out loud**: Haiku built `format_underscore_bytes`, `parse_underscore_kv`, `mask_underscore_email` ... (dictated_turbo name_ok 30/60). Sonnet/Opus mostly turned it back into `_`.
- **The speech model formats names**: turbo wrote "parseDuration", "compareVersions" (camelCase) and "mask-email"; base.en wrote "snake2camel", "Slugify", "RGB". Claude copied them (compareVersions 15 runs, snake2camel 10, Slugify 8).
- **Real behaviour changes (lenient failures)**, both from the transcript, not Claude:
  - slugify, base.en: "return the string untitled spelled U N T I T L E D" -> "spelled UNTITLED"; Haiku 0/5 and Sonnet 0/3 returned "UNTITLED".
  - parse_duration, ramble: turbo wrote the examples as "2D, 3H, 15 meters, 45 seconds" and "1H30M"; Haiku went with uppercase units (8 of 15 ramble runs failed 5/9 tests) and said so: "I used the uppercase units D, H, M, S from your examples, so lowercase letters raise a ValueError". Sonnet 2/3 on ramble_turbo too. The same transcript also says "Units are lowercase only": the transcript contradicted itself.
- Other mishearings Claude shrugged off: "xs" -> "excess", "s" -> "ends", "returns a str" -> "returns a starg"/"strock", "KiB" -> "K-A-B", "mebibyte" -> "midi-Bs".
- One plain logic bug, not voice: format_bytes off-by-one unit index (Haiku typed r4, ramble_base r4, ramble_turbo r0).
- Cost/length: spoken prompts made Haiku write ~30-50% more output tokens (628 typed vs 790-940 spoken), Sonnet/Opus ~10-30% more.

## Name variants (runs, all models)
loon_valid 35, compareVersions 15, mask_underscore_email 10, snake2camel 10, parse_underscore_kv 9, wrap_underscore_words 9, Slugify 8, parse_underscore_duration 7, format_underscore_bytes 6, parseDuration 5, to_underscore_roman 5, compare_underscore_versions 4, RGB_to_hex 3, moving_underscore_average 2, loon_underscore_valid 2, to_lower_roman 1, snake_underscore_to_camel 1.

## Word error rate (transcript vs spoken text, after lowercasing/stripping punctuation)
base.en 8.5-10.1%, turbo 11.6-14.5% (turbo writes digits, "1,024", "K-I-B" and camelCase, which count as errors here, so this WER overstates turbo's mistakes).

## Files
tasks.py, grade.py, make_spoken.py -> spoken.json, speak.py -> audio/*.wav + transcripts.json, run.py, sweep.sh, results_{haiku,sonnet,opus}.jsonl, analyse.py -> analyse.out + summary.json.
