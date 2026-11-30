# EP041 FACTS: "turn reasoning off for classification" (checked 30 Nov 2026)

## The story (AlphaSignal, Fri 27 Nov 2026, Top Model, 3,327 likes)
"LM Studio Brings Alibaba's Qwen3.5-9B to Apple Silicon for 6 GB". It includes this tip: "You can also disable reasoning mode with
enable_thinking=False to get faster, shorter responses for tasks like classification." It also claims 81.7 on GPQA Diamond, "beating
OpenAI's gpt-oss-120b at 71.5".

## Primary source: Qwen/Qwen3.5-9B model card (huggingface.co/Qwen/Qwen3.5-9B, created 27 Feb 2026, last modified 2 Mar 2026)
- "Qwen3.5 models operate in thinking mode by default ... To disable thinking content and obtain direct response" use
  `"chat_template_kwargs": {"enable_thinking": False}` (vLLM/SGLang) or `"enable_thinking": False` (Alibaba Cloud Model Studio).
- GPQA Diamond row in the card's table: GPT-OSS-120B **80.1**, GPT-OSS-20B **71.5**, Qwen3-Next-80B-A3B-Thinking 77.2,
  Qwen3-30B-A3B-Thinking-2507 73.4, **Qwen3.5-9B 81.7**, Qwen3.5-4B 76.2.
  → **AlphaSignal's 71.5 is gpt-oss-20b's score.** Against the 120b model the gap is 81.7 vs 80.1 (+1.6), not +10.2. Qwen's own numbers.
- The card's model is Apache 2.0; 262,144-token native context.

## Why we test it on Claude, not Qwen
- Not testable as pitched here: the LM Studio build is MLX (Apple Silicon only); Qwen publishes no official GGUF ≤ 6 GB for the 9B
  (BF16 safetensors ~18 GB, over our 6 GB local-model rule; same reason as the 29 Nov rejection). The Qwen story itself was already a
  Tokenwright Short (lemo-opuscar trial, 27 Nov, UVUILFSO4bc).
- The tip is general, and every Claude 5.5 model also thinks by default. Claude API facts (Anthropic API docs via the claude-api skill,
  cached 3 Nov 2026):
  - Claude Haiku 5.5: adaptive thinking on by default, default effort **medium**; `thinking: {type: "disabled"}` accepted (effort ≤ high).
    $0.10 / $0.50 per million input/output tokens.
  - Claude Sonnet 5.5: adaptive by default, default effort **high**; `{type: "disabled"}` returns a 400; the off switch is
    `{type: "between_tools"}`. $2 / $10.
  - Claude Opus 5.5: **thinking can't be disabled** (`disabled` = 400 at every effort); effort is the only control, default **medium**.
    $4 / $20.
  - Anthropic's guidance: classification "often do[es] well at low" effort; suggested max_tokens for classification "~256".

## Data used (public, test splits, sampled with seed 41 by lab/fetch.py)
- PolyAI/banking77 test (3,080 rows, 77 intents), 100 items.
- stanfordnlp/sst2 validation (872 rows, 2 labels), 100 items (test labels are hidden).
- facebook/anli test_r3 (1,200 rows, 3 labels: entailment / neutral / contradiction), 100 items. ANLI was written adversarially
  to beat models, so it is the "hard" set.

## Competition (youtube_search, last 7 days, 30 Nov 06:2x UTC)
- "thinking off vs on test": 1 related video (ZeroClaw, mini-PC CPU, 2 questions, 1 run each). "Qwen3.5 9B enable_thinking": 0.
