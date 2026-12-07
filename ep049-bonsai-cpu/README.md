# EP049: Ternary Bonsai 2.5 27B as a coding agent on a CPU with no GPU (Tokenwright, 6–7 Dec 2026)

PrismML's Ternary Bonsai 2.5 27B packs Qwen3.8-27B into 1.76 bits per weight (5.99 GB file). Its card claims FP16-level tool calling and lists
CPU as a backend, but every speed number is a GPU, Mac, laptop iGPU or phone NPU. Here it runs as a coding agent through the EP005 tiny harness
(`../tiny_harness.py`, unchanged system prompt and 5 tools) on a 4-core cloud server (3.6-CPU cap, no GPU), next to Claude Haiku 5.5.

- `start_server.sh`: PrismML llama.cpp `llama-server` (release prism-b12303-ba8becb, ubuntu-x64 CPU build, sha256 in DATA.md) with
  `Ternary-Bonsai-2.5-27B-PTQ1_0.gguf` from huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF in `models/`, binaries in `bin/` (not included).
  Final settings: `-t 3 -c 16384 -np 1 -ctk q8_0 -ctv q8_0 -fa on --jinja --cache-ram 0 -ctxcp 4` (see DATA.md for why).
- `run_agent.py <task> <rep>`: tiny harness v2 over the OpenAI-compatible API, thinking off, max 30 turns, wall cap. Needs `../../EP005-agent-harness/lab`
  (`tiny_harness.py`, `race.py`, `tasks/`), i.e. this repo's root files + `tasks/`. One JSON row per run in `results.jsonl`; transcripts in `runs/*/transcript.json`.
- `haiku_ref.py`: Claude Haiku 5.5 on the same harness/tasks (`haiku_results.jsonl`).
- `think_probe.py`, `think_code.py`: thinking on (effort xhigh) for one turn: the first turn, and the code-writing turn replayed from slugify run 1
  (`think_code_turn_messages.json`). Rows in `think_results.jsonl`.
- `analyse.py` → `summary.json`, `analyse.txt`. `sysmon.sh` logged load/memory every 30 s (`sysmon.log`). Server logs kept for per-turn timings.

Headline: 11 of 12 tasks passed, 0 errors in 115 tool calls; passing tasks took a median 14.6 min vs 6.1 s for Haiku (~140×). The failure:
slugify run 3 edited one regex line 11 times in an hour (drop symbols vs turn them into hyphens), passing one test and breaking the other each time.
Reading the prompt ran at 2.3 tok/s, writing at 1.5 tok/s (the card's RTX 4090: 3,452 tok/s reading). Default server settings grew to 10.4 GB peak.
Write-up with every number and every incident: `DATA.md`.
