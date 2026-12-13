# EP063 FACTS (checked 13 Dec 2026, ~22:20 UTC)

## Story
- AlphaSignal Sunday Deep Dive, Sun 13 Dec 2026 17:08 UTC, Ben Dickson: "Inside Qwen4-35B: Four Tricks Powering Local AI Agents"
  ("How Qwen4-35B brings cloud-grade intelligence to your device").
- Builder claim in it: the model defaults to "high" reasoning with "preserve_thinking" on. "Lowering it to low in multi-turn agent
  loops can backfire: Alibaba warns that shallow analysis causes failures and retries that increase total latency and token usage."

## Primary source: Qwen/Qwen4-35B-A3B model card (huggingface.co/Qwen/Qwen4-35B-A3B), read 13 Dec 2026
- Effort levels: xhigh ("complex tasks where quality matters most"), high ("common tasks (default)"), low ("fast responses with minimal
  thinking"), off ("disables thinking entirely"). Default reasoning_effort="high", preserve_thinking enabled.
- Warning, verbatim: "In multi-turn agentic tasks, lower reasoning effort does not always reduce overall task completion time."
  Lower effort "can also lead to insufficient analysis, more failures, and repeated retries," which "may increase total latency and token consumption."
- Apache-2.0. 35B total / 3B active + 20B n-gram embedding + 2B MTP (Hub: 57B params BF16). Hybrid Gated DeltaNet + Qwen Sparse Attention, 1M context.
  MTP update dated 2026/12/07. No explicit release date on the card (citation says December 2026).
- The card gives NO numbers for the warning.

## Other numbers in the newsletter (theirs, not ours)
- Artificial Analysis Intelligence Index 25 (leads 4B–40B open weights); high effort averages 205,000 output tokens per task on the AA index.
- Community 300-question test: 1.3% confident-wrong vs 8.7% (Qwen3.8-27B); 12-hour Pi Coder run, 3,191 calls, 5.07M output tokens.
- Weights BF16 114 GB, FP8 60.2 GB, quants 21–37 GB: too big for this box (6 GB local-model rule). So we test the CLAIM, not the model.

## What we test instead (why Claude)
- Claude 5.5 API has the same knob: output_config.effort = low | medium | high | xhigh | max (checked live 13 Dec 22:10 UTC, SDK 2.17.0;
  "off" is rejected: "Input should be 'low', 'medium', 'high', 'xhigh' or 'max'").
- Smoke check: on "Is 1001 prime? one word", Haiku 5.5 thought at high/xhigh/max, not at low/medium.

## Competition (YouTube, last 7 days)
- "Qwen 4 35B-A3B Reasoning Levels Benchmarked" (Unbiased Bob, 12 Dec): recommends LOW. "Is GPT-6.3 Astra Worth Max Effort? I Ran All Five"
  (AI-Driven Coder, 13 Dec): one coding job. Nobody counts total tokens + retries per finished agent task, with hidden tests, n>=3.
