# EP091 DATA: the three-tier AI stack, tested (27-28 Dec 2026, 22:12-02:30 UTC)

## Claim tested
AlphaSignal Sunday Deep Dive, 27 Dec 2026 (Ben Dickson), "Why 2027 can be the breakout year for local AI": a three-tier stack, with
Tier 1 local models "at zero marginal cost", Tier 2 flash-level models, and Tier 3 frontier models (Claude Opus / Fable) only for
"the 1-2% of the tasks" that can't be done locally. Also: "Give it a local coding task, see how it does."

## Setup
- 24 single-function Python tasks (tasks.py), 8 easy / 8 medium / 8 hard. Each spec shows the signature, rules and 3 worked examples.
  - easy: palindrome, rle_encode, flatten, chunk, roman_to_int, second_largest, caesar, most_common_word
  - medium: merge_intervals, int_to_roman, parse_duration, version_compare, wrap_text, spiral_order, eval_rpn, group_anagrams
  - hard: eval_expr (exact Fraction parser), add_business_days, lru_hits, longest_valid_parentheses, human_bytes, parse_csv_line, topo_sort, glob_match
- Hidden tests (check.py): hand-written edge cases + the 3 examples + 300 random inputs per task, compared with a reference implementation
  (ref/*.py, every reference passes 100%). 305-315 cases per task. Exceptions must match the reference's type. 2 s per call.
- Same prompt for every model, one shot, no tools, no system prompt, no feedback. 3 runs (reps) of every task per model = 72 runs per model.
- Models:
  - Tier 1 local: Google Gemma 4 E4B-it, official QAT Q4_0 GGUF (google/gemma-4-E4B-it-qat-q4_0-gguf, 5.15 GB, sha256 = HF LFS oid 676c3507...baee).
    llama.cpp llama-server b12303 on the CPU (AMD EPYC, 3 threads, nice 10, ctx 8192, q8_0 KV cache), `--jinja` default template
    (the template turns thinking ON: the model writes a hidden plan before the code), sampling temp 1.0 / top_p 0.95 / top_k 64 (card values), max 7,500 tokens.
  - Tier 2: claude-haiku-5-5. Tier 3: claude-opus-5-6. API defaults (adaptive thinking), max_tokens 32,000, streaming.
- Router (computed afterwards from the same runs, summarize.py): take the local answer if its code passes the 3 examples shown in
  the request; otherwise use Haiku's answer for the same task/rep; if that fails its examples too, use Opus.
- Machine: Quill cloud server, container capped at 3.6 CPUs / 11 GB, shared with other jobs (load ~3.5-4, host steal ~3-9%).
  llama-bench at start: 74 tok/s prompt, 14.6 tok/s generation (3 threads). Real sweep average: 10.8 output tok/s.

## Results (summary.json)
| arm | right (hidden tests 100%) | easy | medium | hard | passed own examples | API cost (72 runs) | median s/task | total s |
|---|---|---|---|---|---|---|---|---|
| Gemma 4 E4B (local CPU) | 56/72 (78%) | 22/24 | 21/24 | 13/24 | 58/72 | $0 | 183 s | 14,387 s (4.0 h) |
| Haiku 5.5 | 72/72 | 24 | 24 | 24 | 72/72 | $0.0241 | 3.2 s | 289 s (4.8 min) |
| Opus 5.6 | 72/72 | 24 | 24 | 24 | 72/72 | $0.568 | 4.6 s | 359 s |

- Gemma output tokens: median 1,958 per task (thinking included), 155,522 total; slowest task 596 s (human_bytes r0); every run ended with stop (no truncation).
  Haiku median 407 output tokens, Opus 266.
- Cascade: local answered 58/72; 14 went up to Haiku; Haiku fixed all 14 (each passed its examples and every hidden test); Opus got 0 of 72 (0%, vs the article's 1-2%).
  - Final: 70/72 right (97%). 2 wrong answers got through: glob_match r1 (307/311) and r2 (300/311). Both passed the 3 examples but treat "[]]"
    wrongly (spec: "a ] right after [ is a literal member of the set", so "[]]" must match "]"; Gemma returns False). The router can only check what the examples show.
  - Cascade API cost $0.0072 vs Haiku alone $0.0241 (saves $0.0169, 1.7 cents) vs Opus alone $0.568. Cascade wall time 14,461 s (local 4.0 h) vs Haiku alone 289 s.
- Escalated (failed its own examples), 14:
  - group_anagrams x3: function named group_anagram_words (code itself fine; tests can't call it).
  - business_days x3 (0/3 right): r0: "1 business day before Sunday 27 Dec 2026" -> 2026-12-26 (a Saturday; right: Fri 2026-12-25), and the visible example (24 Dec + 1 with 25 Dec a holiday) -> 2026-12-25 (the holiday). r1/r2: same inputs -> Thu 2026-12-24 and Tue 2026-12-29 (right: Mon 2026-12-28).
  - eval_expr x3: "-(2+3)*2" SyntaxError (r0), an f-string syntax error in its own demo code at import (r1), "--4" (r2).
  - caesar x2: caesar("Mixed 123", 13) -> "Zikeq 123" (right: "Zvkrq 123").
  - csv_line x2: 'a"b,c' raised ValueError (quote inside an unquoted field is a normal character) (r0); '"he said ""hi"""' (r2).
  - glob_match r0: "[]]" vs "]" (visible example failed this time).
- Back-of-envelope electricity (assumption, not measured): a laptop at ~40 W for the 4.0 h of local generation = 0.16 kWh; at $0.20/kWh = ~3.2 cents.
  That is more than Haiku's whole 72-task bill (2.4 cents) and about 2x the cascade's saving (1.7 cents). This server's power draw was not measured.

## Earlier reference for Tier 3 (EP081, 22 Dec 2026, same harness style)
- Python float format spec (format(float, spec), every flag): Haiku 5.5 1/3, Opus 5.6 6/6. That's the kind of task where Opus earns its price.

## Caveats
- Small local model: Gemma 4 E4B (4.5B effective, 8B with embeddings), not the 26-30B "laptop" models in the article (need ~20+ GB RAM; this container has 11 GB and the channel rule is models <= 6 GB).
- Single functions with full specs and examples; not multi-file work or agents. Tasks written by me; Haiku/Opus at ceiling means the tasks are easy for cloud models.
- CPU speed is this shared server's (3 threads, other jobs running); a laptop GPU/Apple chip would be several times faster.
- Thinking ON for Gemma (template default); thinking OFF would be faster and probably less accurate (not measured).
- The router is the simplest kind (run the examples in the request); real routers may use confidence scores or tests.
- API spend: $0.618 at list prices (Haiku $0.10/$0.50, Opus $4/$20 per M tokens), incl. a $0.025 pilot (pilot Gemma runs used a 3,000-token cap that cut thinking short; discarded, in discarded/).
