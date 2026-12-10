# EP057 lab DATA: chat question vs coding-agent task, counted with OpenAI's "active tokens" rule

Run 10 Dec 2026, 22:03–22:14 UTC, cloud box (load < 1, API-only). Model: Claude Sonnet 5.5 (`claude-sonnet-5-5`) for every arm.
Default effort (adaptive thinking on; thinking tokens are counted as output, like OpenAI counts reasoning tokens).
Total spend: $2.71 for the 90 saved runs (+ ~$0.05 for 15 early chat calls whose replies were lost to a ThinkingBlock parse bug; excluded).

## Rule (OpenAI, "Inference Water and Energy Use", 9 Dec 2026, footnote 4)
active tokens = uncached context tokens + generated tokens. Cache reads are left out.
For Claude: active = input_tokens + cache_creation_input_tokens + output_tokens. We also report "processed" = active + cache reads.
OpenAI splits each engine's measured GPU energy by active tokens (R² 0.86 within a model family). We do NOT know Claude's Wh per token,
so all results are ratios against our own chat median, same model.

## Arms (n = 3 runs per item)
- chat: 12 everyday questions (email rewrite, recipe, regex, SQL, translate…), one API call, no system prompt. 36 runs.
- claude_code:small: Claude Code 2.1.337 headless (`claude -p`, Sonnet 5.5, no MCP, clean config) on 5 small repo tasks (bug fixes, implement a function, add a CLI flag, rename). 15 runs.
- session: the same 5 tasks in ONE Claude Code prompt/session. 3 runs.
- claude_code:real: a real library (more-itertools at bb951d4, 10 Dec 2026; 943 tests) with one injected off-by-one bug in windowed(). 3 runs.
- tiny_cache / tiny_nocache: our 69-line tiny harness (EP005: 5 tools, read whole files) with and without prompt caching, same tasks.

## Results (medians; x = vs chat median of 288 active tokens)
| arm | n | pass | active | x chat | processed (incl. cache reads) | x chat | output | $/run | secs |
|---|---|---|---|---|---|---|---|---|---|
| chat | 36 | – | 288 | 1.0 | 288 | 1.0 | 252 | 0.004 | 2.7 |
| Claude Code, small task | 15 | 15/15 | 7,949 | 27.6 | 75,133 | 261 | 714 | 0.042 | 7.8 |
| Claude Code, 5 tasks in one session | 3 | 3/3 | 13,851 | 48.2 | 173,169 | 602 | 1,942 | 0.065 | 16.0 |
| Claude Code, real repo bug | 3 | 3/3 | 10,801 | 37.6 | 99,135 | 345 | 1,606 | 0.051 | 82.5 |
| tiny harness, cache on, small | 15 | 15/15 | 2,169 | 7.5 | 6,807 | 23.7 | 733 | 0.026 | 8.0 |
| tiny harness, cache OFF, small | 15 | 15/15 | 6,816 | 23.7 | 6,816 | 23.7 | 774 | 0.042 | 8.9 |
| tiny harness, cache on, real repo | 3 | 3/3 | 71,939 | 250 | 145,824 | 507 | 1,192 | 0.197 | 80.9 |

Chat detail: median 288, mean 408, range 73 (reverse a list) to 1,423 (UK postcode regex, long thinking). Thinking appeared in 15 of 36 replies.

## Findings
1. One small Claude Code task = ~28 chat questions of active tokens (7,949 vs 288). OpenAI's whole mean-vs-median gap is 2.9 / 0.33 = 8.8x.
2. Where it goes: Claude Code output is only ~714 tokens per small task (close to a chat answer); ~7,200 are cache WRITES (new context: per-run system prompt parts, file contents, tool results). Cache READS are ~67K per small task (system prompt + tools re-read every turn) and are what OpenAI's rule leaves out. Counting them, a task is ~261x a chat question.
3. Five tasks in one session: 13,851 active vs 5 separate runs = 43,863 (sum of per-task medians). Batching shares the setup cost: 3.2x less.
4. Prompt caching: tiny harness small tasks 2,169 active with cache vs 6,816 without (3.1x). Without the cache every turn re-sends the whole history.
5. Tools matter more on a real repo: the tiny harness reads whole files (more.py is 5,685 lines) → 71,939 active (250x chat), $0.20/run. Claude Code (checked in one stream-json rerun, verify_t6_stream.jsonl) ran the tests, printed lines 1065–1110 of more.py with sed, fixed it → 10,801 (38x), $0.05/run. On the toy tasks the tiny harness was the cheapest (7.5x). Same model, same bug, 6.7x difference.
6. Cross-run cache: identical prefixes are reused across separate runs within minutes (tiny t4 reps 1–2 had 0 cache writes; Claude Code's shared system prompt was read from cache even on the first task). So the same task costs less active tokens when someone just ran something similar.

## Caveats
- Ratios are tokens, not watt-hours. OpenAI's rule weighs input and output tokens equally; in practice a generated token costs more compute than a prefilled one, and cache reads are cheaper, not free.
- Our "chat median" is 12 of our own prompts, not OpenAI's traffic; ChatGPT queries include images, audio, search.
- One model (Sonnet 5.5), 3 runs per item, toy tasks + one real bug. Claude Code version 2.1.337. Times include running the test suites.
- Anthropic publishes no per-query energy figure; nothing here is an energy measurement of Claude.

Files: energy_lab.py (runner), analyse.py → summary.json, results.jsonl (raw usage per run, per-call usage for tiny runs), tasks/ (t1–t5 from EP005, t6_real = more-itertools + bug, see t6_real.SOURCE.txt), openai_report.txt (report text).
