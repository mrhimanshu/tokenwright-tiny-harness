# EP067 DATA: do parallel tool calls make a Claude agent faster? (15 Dec 2026, 22:20–23:10 UTC)

Run: `python run.py claude-haiku-5-5 default,serial,prompted,split,loop 3` (reads the Anthropic key from ~/.config/anthropic/key), then `python analyse.py`. Video: Tokenwright EP067.

Claim tested (DeepSeek change log 14 Dec 2026, V4.1-Flash-1214): parallel tool calls "significantly reduce the number of waits for tool results and greatly shortens end-to-end task time", "with total output length similar". No number given. We test the idea on Claude (parallel tool use is on by default in the Claude API), not DeepSeek (510 GB weights; no DeepSeek key on this box).

## Setup
- Fake online-shop world (world.py): 8 tools (weather, stock price, FX rate, find customer, list orders, get order, track shipment, read file). Every call sleeps exactly 1.0 s. Unknown ids return an error (counts as a "guessed/bad call").
- 12 jobs with checked answers: 4 fan-out (all calls independent: 6 cities, 5 tickers, 5 config files, 8 orders), 4 chains (each call needs the previous result), 4 mixed (parallel stages, e.g. 4 customers x 4-step chain = 16 calls in 4 rounds).
- Arms: default (parallel allowed, the turn's calls executed concurrently); serial (`tool_choice: {type: auto, disable_parallel_tool_use: true}`); prompted (default + Anthropic's `<use_parallel_tool_calls>` system prompt from the docs); split (each tool_result sent in its own user message, the docs' "wrong" format); loop (default API, but the harness runs the turn's calls one after another).
- Models: Claude Haiku 5.5 (n=3 per job x arm, all 5 arms), Sonnet 5.5 (n=2, all 5 arms), Opus 5.5 (n=2 default + serial; prompted 15 of 24 before the budget cap; no split/loop). Default effort, max_tokens 8000. 6 runs at a time, arms shuffled.
- 363 runs, $4.91 (same price table as EP057–EP066). Raw: results_*.jsonl (every call, batch sizes, timings, tokens, answers). analyse.py → analyse.out, summary.json.

## Results (median wall time per run, seconds)
| | Haiku default | Haiku serial | Haiku loop | Sonnet default | Sonnet serial | Sonnet loop | Opus default | Opus serial |
|---|---|---|---|---|---|---|---|---|
| fan-out (4 jobs) | 3.4 | 9.3 | 7.7 | 4.8 | 12.8 | 9.7 | 5.0 | 11.7 |
| chain (4 jobs) | 7.0 | 7.0 | 7.0 | 8.3 | 8.7 | 8.8 | 8.4 | 8.4 |
| mixed (4 jobs) | 5.8 | 14.2 | 11.8 | 7.8 | 19.6 | 14.1 | 10.3 | 25.3 |
| 6 cities (f1) | 2.9 | 9.7 | 8.0 | 4.4 | 13.5 | 9.7 | 4.7 | 12.9 |
| 4 customers, 16 calls (m1) | 10.2 | 26.0 | 21.9 | 12.9 | 34.6 | 25.0 | 18.1 | 44.2 |

- Claude batched on its own: all 188 fan-out/mixed runs with parallel allowed used multi-call turns; rounds matched the minimum possible on every job except Sonnet f4 (8 orders, 2 rounds in some runs) and c3 (FX rate fetched separately; Opus batched it 3 times = the only multi-call turns on chain jobs, 3 of 91).
- Chains: no speed-up (Haiku 7.0 vs 7.0 s). 0 guessed/bad calls in all 363 runs: Claude never asked for an id it did not have yet.
- Prompted: no speed change (Haiku fan 3.2 vs 3.4 s, mixed 5.8 vs 5.8); +~660 input tokens per run (Haiku 5,557 vs 4,898), +8% cost.
- Split (wrong result format): no change on these models (Haiku 5.0 vs 5.1 s overall, identical batching).
- Output tokens about the same with parallel on or off (Haiku 540 vs 529, Sonnet 524 vs 521, Opus 545 vs 559): DeepSeek's "similar output length" holds for Claude too.
- Input tokens: serial re-sends the growing conversation on every round trip: Haiku 10,788 vs 4,898 (2.2x), cost per run 1.76x; Sonnet 1.74x; Opus 1.86x.
- Loop executor (Claude batches, harness runs calls one by one): keeps ~1/4 of the fan-out gain for Haiku (7.7 s vs 3.4 parallel / 9.3 serial); m1 21.9 s vs 10.2 / 26.0.
- Accuracy: 360/363 correct. The 3 wrong answers are all Sonnet 5.5 subtraction slips on m4 (409.25 − 213.50 written as 95.75 twice in serial, 185.75 once in loop); 0 wrong in default/prompted/split.

## Caveats
- Fake tools with a fixed 1 s latency: slower real tools widen the gap, faster ones shrink it. Wall time includes API latency (shared, variable); arms were interleaved.
- n=2–3 per job x arm; Opus prompted incomplete (budget), Opus split/loop not run.
- Claude, not DeepSeek: this tests the idea (parallel tool calls), not DeepSeek's model.
