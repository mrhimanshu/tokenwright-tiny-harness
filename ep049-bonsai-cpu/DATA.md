# EP049 DATA: Ternary Bonsai 2.5 27B as a coding agent on a CPU with no GPU (our runs, 6–7 Dec 2026, 22:00–04:30 UTC)

Machine: Quill cloud server, AMD EPYC 9354P (AVX-512), container capped at 3.6 CPUs (cgroup cpu.max 360000/100000) and 11.8 GB RAM, shared with other jobs, no GPU.
Model: prism-ml/Ternary-Bonsai-2.5-27B-GGUF, file Ternary-Bonsai-2.5-27B-PTQ1_0.gguf (5,993,834,848 B; sha256 929560ec…0dbbe = HF LFS oid).
Runtime: PrismML-Eng/llama.cpp release prism-b12303-ba8becb, llama-…-bin-ubuntu-x64.tar.gz (sha256 918384b7…343e = GitHub asset digest), CPU backend.
Server: `llama-server -c 16384 -np 1 -ctk q8_0 -ctv q8_0 -fa on --jinja --temp 0.7 --top-p 0.8 --top-k 20 --min-p 0` (+ see restarts below), nice 10.
Harness: EP005 tiny harness v2, unchanged system prompt + 5 tools (list_files, read_file, write_file, edit_file, run_tests), via the OpenAI-compatible API
(lab/run_agent.py). Tasks: EP005 t2_slug, t3_page, t4_cli, t5_rename (t1_shop skipped: its 820-line file alone would take ~1 h to read at 2 tok/s).
Thinking OFF for the agent runs (`enable_thinking: false`); max 30 turns, max 4,000 tokens per turn, wall cap 40 min (runs 1–4) then 60 min (runs 5–12).
Raw: results.jsonl (12 rows, per-turn timings + tool log), runs/*/transcript.json, haiku_results.jsonl, think_results.jsonl, bench_t.log, sysmon.log, server*.log.

## 1. Speed (llama-bench, quiet machine, before the agent runs)
| threads | prompt pp256 | decode tg32 |
|---|---|---|
| 3 | 2.07 ± 0.02 tok/s | 1.53 ± 0.06 tok/s |
| 4 | 2.34 ± 0.00 tok/s | 1.52 ± 0.11 tok/s |
Inside the agent runs (server timings): prompt median 2.02 tok/s (turns with ≥100 new tokens), decode median 1.47 tok/s (turns with ≥50 tokens).
Model card, same PTQ1_0 file: RTX 4090 prefill 3,452 tok/s (pp2048), decode 112. Galaxy S26 Ultra NPU (Q2_0) prefill 137, Apple M4 Pro (PQ2_0, Metal) 126.
→ prompt reading here is ~1,500× slower than the card's RTX 4090 and ~60× slower than its phone NPU. The card publishes no CPU-only numbers.

## 2. Agent tasks (thinking off): 11 of 12 passed, 0 tool errors in 115 tool calls
| task | run 1 | run 2 | run 3 |
|---|---|---|---|
| t2_slug (write slugify) | PASS 16.8 min, 7 turns | PASS 16.1 min, 7 turns | **FAIL** 60.7 min, 27 turns (time cap) |
| t3_page (fix pager) | PASS 8.9 min, 5 turns | PASS 11.3, 5 | PASS 13.1, 5 |
| t4_cli (add --json) | PASS 20.2 min, 6 turns | PASS 14.6, 6 | PASS 15.3, 5 |
| t5_rename (rename everywhere) | PASS 14.9 min, 5 turns | PASS 14.0, 5 | PASS 14.0, 5 |
- Passing runs: median 14.6 min (8.9–20.2). Median new prompt tokens per task 1,060, output 484.
- **The failure (t2_slug run 3):** the tests need `"What's new, in AI?" → "whats-new-in-ai"` (drop the apostrophe) and `"GPT 6 vs Claude 5.5" → "gpt-6-vs-claude-5-5"` (dot → hyphen).
  The model's line `re.sub(r"[^0-9a-z\s]", "-", text.lower())` fails the first; it edited it to `""` (fails the second), then back, then again:
  **11 edits of the same line** (+3 whole-file rewrites), 9 test runs alternating FAIL test_punctuation (4) / FAIL test_numbers (5), 29 tool calls, 0 tool errors,
  until the 60-minute cap. It never split the two cases. (runs/t2_slug-nothink-3-*/transcript.json)
- **Claude Haiku 5.5, same harness and tasks (haiku_results.jsonl, 6 Dec 22:35 UTC):** 12/12 passed, median 6.1 s (max 7.1 s), 4–5 turns,
  ~$0.0008 per task (EP005 fitted prices). Median Bonsai passing task / median Haiku ≈ 144× (≈140×).

## 3. Memory and the shared machine (incident, kept in the data)
- Default llama-server settings (prompt cache `--cache-ram` 8192 MiB, default checkpoints): RSS 9.5 GB (5.6 GB model file pages + 3.9 GB anon) after the first 2 tasks,
  VmHWM 10.4 GB; anon grew to 5.7 GB. With another job (a 1.7 GB transcription) on the box, the container hit its 11.8 GB cap, file pages (the model) were evicted,
  and turns fell to 0.13–0.22 tok/s decode.
- Restart 1 (23:34 UTC): `--cache-ram 0 -ctxcp 4` → anon 0.84 GB, RSS ~6.7–7.3 GB. Slot prefix reuse still worked (cache_n > 0 on follow-up turns).
- Restart 2 (00:05 UTC): 4 → 3 threads. With the other job using ~1 CPU, 4 threads under the 3.6-CPU cap were throttled (decode 0.20 tok/s); 3 threads gave 1.54 tok/s.
- Runs 1–3 (t2/t3/t4 rep 1) ran before the restarts (4 threads, cache on, quiet); runs 4–12 after (3 threads, cache off). The aborted t5 rep-1 attempts were deleted and re-run.
- Load over the agent runs (sysmon.log, 30 s samples from 23:33): load1 median 3.76, max 9.86.

## 4. Thinking on (effort xhigh, as every card benchmark), think_results.jsonl
| probe | try | time | output tokens | result |
|---|---|---|---|---|
| first turn of t2_slug (system + task only) | 1 | 5.2 min (incl. reading 550-token prompt) | 31 (77 chars of thinking) | list_files |
| first turn | 2 | 0.4 min (prompt cached) | 34 | list_files |
| code-writing turn (slugify run 1 after reading slug.py, tests, run_tests.py; 508 new prompt tokens) | 1 | 27.0 min | 2,000 (cap; 6,777 chars of thinking) | **no code**: still deciding how to treat the apostrophe in "What's" |
| code-writing turn | 2 | 10.5 min (prompt cached) | 902 (2,095 chars) | write_file |
| code-writing turn | 3 | stopped by me at 38.3 min | 1,702 so far | no tool call yet; host CPU steal hit 69% (vmstat) and decode fell to ~0.3 tok/s |
Sampling for thinking: temp 1.0, top-p 0.95, top-k 20, min-p 0 (card). The first-turn probe was planned as 3 medium + 1 xhigh; I switched to the code turn after 2
xhigh first turns showed nothing (a trivial list_files). n = 3 code turns, one cut short: a probe, not a measurement.
For scale: the AlphaSignal deep dive says a DeepSWE task averages 150 tool calls and a 92,000-token median context; 92,000 / 2.3 tok/s ≈ 11 h just to read it once.

## Caveats
4 small Python tasks × 3 runs; one shared CPU server; thinking off for the agent runs; sampling temp 0.7 / top-p 0.8 / top-k 20, presence penalty 0
(the card's non-thinking preset says presence_penalty 1.5). Not tested: Q2_0 (7.67 GB, stock llama.cpp) and PQ2_0 (7.25 GB), over our 6 GB local-model rule.
Card benchmark numbers (DeepSWE etc.) are PrismML's, not ours.
