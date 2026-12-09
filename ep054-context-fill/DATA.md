# EP054 DATA: does Claude get worse as its 1M context window fills? (my runs, 9 Dec 2026, 06:02–06:09 UTC)

Code: lab/fill.py (build + run + score), lab/sweep.sh, lab/analyse.py · raw: lab/results.jsonl (30 runs) + lab/smoke.jsonl (2 smoke runs) · summary: lab/summary.json
Spend: **$6.15** for 32 API calls (over the ~$5 guideline: the hard and chain checks were added after the easy sweep came back perfect).

## Setup
- A fake but realistic coding session, one user message: an "agent" reads Python 3.11 standard-library files (`TOOL read_file(Lib/x.py)` blocks,
  big files as 40K-char slices) with short user/assistant lines between them, padded to a target size. Token counts from the API's usage field.
- Ten project settings are planted at random depths (staging DB port, webhook retries, checkout flag, release branch, alerts channel,
  export timeout, reports bucket, cleanup cron, billing owner, minimum Python). Values are random per seed.
- At the end: "give me the current value of each setting" as JSON. Scored exact match: correct / stale (an older value) / distractor / other.
- Three versions:
  - **easy**: "Decision: X is 5418. Please remember it." and, for 5 of 10, "Change of plan: X is now 5466, not 5418." Question names each setting in words.
  - **hard**: mentioned in passing ("btw ops moved staging postgres, it listens on 5418 now"); for 5 of 10 the change appears ONLY as a git diff in
    tool output (`-STAGING_DB_PORT = "5418"` / `+STAGING_DB_PORT = "5466"`); the other 5 get a rejected proposal ("what if it were 5466? ... nah, forget it").
    Question gives only the key names (staging_db_port, ...).
  - **chain**: casual mentions; 3 settings then change 6 times each through config-diff commits (18 commits). Also asks how many config commits were pulled.
- Model: Claude Haiku 5.5 (claude-haiku-5-5, 1M context), API defaults (adaptive thinking, effort medium), streaming, max_tokens 16000, no prompt caching.
  n = 3 seeds per cell, cells run in shuffled order. Sonnet/Opus not run (budget).
- Prices: Haiku 5.5 $0.10/$0.50 per MTok up to 100K-token prompts, $0.50/$2.50 above (cost per call from usage).

## Results (Haiku 5.5; medians over 3 runs)
| version | fill (tokens) | % of 1M | correct | stale | first token | full answer | $ per question |
|---|---|---|---|---|---|---|---|
| easy | 11.6K | 1% | 30/30 | 0 | 0.49 s | 1.7 s | $0.0014 |
| easy | 105K | 10% | 30/30 | 0 | 0.69 s | 2.0 s | $0.053 |
| easy | 254K | 25% | 30/30 | 0 | 1.54 s | 1.9 s | $0.127 |
| easy | 511K | 51% | 30/30 | 0 | 2.18 s | 2.7 s | $0.256 |
| easy | 976K | 98% | 30/30 | 0 | 4.68 s | 5.1 s | $0.488 |
| hard | 12K | 1% | 30/30 | 0 (0 distractor) | 0.51 s | 3.7 s | $0.0017 |
| hard | 254K | 25% | 30/30 | 0 (0) | 1.58 s | 5.8 s | $0.130 |
| hard | 976K | 98% | 30/30 | 0 (0) | 4.22 s | 7.9 s | $0.491 |
| chain | 13.7K | 1% | 30/30, commits 18/18/18 | 0 | 0.61 s | 5.1 s | $0.0020 |
| chain | 978K | 98% | 29/30 + 1 format slip ("510s" for 510), commits 18/18/18 | 0 | 4.94 s | 17.1 s | $0.495 |

- Total: 300 setting questions + 6 commit counts. **Zero stale values, zero rejected-proposal answers**, one formatting slip (at 98% full, chain).
- Cost: 976K vs 11.6K = **~350x per question** (84x the tokens, and Haiku's per-token price is 5x above 100K tokens).
  Crossing 100K: 9x the tokens cost 37x as much.
- Wait: first token 0.5 s → 4.7 s at 98% (**~9.5x**). Full answer in chain mode 5.1 s → 17.1 s (3.4x).
- On paper, with prompt caching (reads 0.1x input) a 976K-token turn would cost ~$0.049 instead of $0.49 (not measured here).

## What this does NOT show
- Only one model (Haiku 5.5). Only state-recall tasks (settings, changes, counts), not long reasoning or code editing over the whole context.
- Synthetic session: stdlib code as filler, planted settings in plain text. Real sessions have more look-alike values.
- Chroma's Context Rot study (2025 models, 18 LLMs) found drops with distractors and low question-needle similarity; my hard version adds both and still saw none on Haiku 5.5.
