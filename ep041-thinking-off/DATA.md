# EP041 DATA: thinking off vs on for classification, Claude 5.5 (my runs, 30 Nov 2026)

Raw: lab/results.jsonl (Haiku + Sonnet, 7,200 calls), lab/results_opus.jsonl (900 calls). Summary: lab/summary.json, lab/analyse.txt.
Setup: 3 public test sets × 100 sampled items (seed 41): SST-2 (sentiment, 2 labels), banking77 (77 intents), ANLI round 3
(entail / neutral / contradict; built adversarially). Same system prompt for every arm ("Reply with the label only"), exact-label scoring.
3 reps per item per arm (Opus: 50 items per set × 3 reps, to stay in budget). max_tokens 8,000 except the cap256 arm.
8 workers, arms shuffled together so server load hits them alike. Latency = wall time of the API call from this server.
Total API cost **$4.77** (8,100 calls).

## Headline table (all 3 sets, accuracy %, 95% bootstrap CI)
| arm | acc | CI | median s | p90 s | out tokens | $ per 1,000 | thought on |
|---|---|---|---|---|---|---|---|
| Haiku 5.5 thinking **off** | **79.2** | 76.6–81.9 | 0.76 | 0.98 | 7 | **0.040** | 0% |
| Haiku low | 78.9 | 76.2–81.6 | 0.72 | 1.05 | 14 | 0.044 | 4% |
| Haiku **default (medium)** | **79.3** | 76.7–81.9 | 0.79 | 1.50 | 48 | **0.060** | 25% |
| Haiku **high** | **84.6** | 82.1–87.0 | 0.90 | 1.91 | 99 | 0.086 | 52% |
| Haiku default, max_tokens 256 | 77.3 | 74.7–80.0 | 0.79 | 1.45 | 44 | 0.058 | 24% |
| Sonnet 5.5 **off** (between_tools) | **86.1** | 83.9–88.2 | 0.86 | 1.75 | 8 | **0.80** | 0% |
| Sonnet low | 85.6 | 83.3–88.0 | 0.90 | 2.18 | 11 | 0.84 | 0% |
| Sonnet **default (high)** | **87.0** | 84.7–89.1 | 1.09 | 2.61 | 33 | **1.06** | 6% |
| Opus 5.5 low (can't be turned off) | **89.8** | 86.9–92.4 | 1.08 | 2.20 | 29 | 2.03 | 22% |
| Opus **default (medium)** | 89.1 | 86.2–92.0 | 1.29 | 2.88 | 58 | 2.60 | 44% |

## Per set (accuracy %)
| arm | SST-2 | banking77 | ANLI |
|---|---|---|---|
| Haiku off | 94.3 | 82.0 | **61.3** |
| Haiku low | 95.0 | 84.7 | 57.0 |
| Haiku default | 95.0 | **87.0** | **56.0** |
| Haiku high | 95.7 | 88.0 | **70.0** |
| Haiku default, cap 256 | 94.0 | 84.0 | 54.0 |
| Sonnet off | 98.0 | 88.0 | 72.3 |
| Sonnet low | 97.7 | 85.7 | 73.3 |
| Sonnet default | 97.3 | 88.7 | 75.0 |
| Opus low | 98.0 | 96.0 | 75.3 |
| Opus default | 96.7 | 95.3 | 75.3 |

## Key findings
1. **Thinking off cost nothing overall on Haiku and Sonnet**: Haiku off 79.2 vs default 79.3 (paired: 57 vs 58 items flipped each way of 900);
   Sonnet off 86.1 vs default 87.0 (26 vs 34 of 900, inside the CI). It was **33% cheaper on Haiku** ($0.040 vs $0.060 per 1,000) and
   **24% cheaper on Sonnet** ($0.80 vs $1.06).
2. **But it isn't free per task**: on banking77, Haiku off lost 5 points to the default (82.0 vs 87.0; 9 vs 24 paired); on ANLI it *gained* 5
   (61.3 vs 56.0; 44 vs 28). The two cancel out in the average.
3. **"Faster" barely shows on the median**: Haiku 0.76 s off vs 0.79 s default; Sonnet 0.86 vs 1.09 s. The gain is in the slow tail:
   Haiku p90 0.98 vs 1.50 s (−35%); Sonnet p90 1.75 vs 2.61 s (−33%). Claude already skips thinking on most easy items (Haiku default thought on
   25% of calls, Sonnet default on 6%).
4. **The switch that mattered was UP, not off**: Haiku at high effort = 84.6 (+5.3 over default), ANLI 70.0 (+14 over default), still
   $0.086 per 1,000 calls, about 1/12 of Sonnet's default.
5. **Opus 5.5 can't turn thinking off** (400). Low effort scored 89.8 vs 89.1 default, 22% cheaper ($2.03 vs $2.60) and p90 2.20 vs 2.88 s.
6. **The "max_tokens 256 for classification" trap**: with thinking on (Haiku default), 41 of 900 calls (4.6%) ran out of tokens while
   thinking and returned **no answer at all** (stop_reason max_tokens, empty text): 27 of 300 on ANLI (9%), 12 on banking77, 2 on SST-2. Those
   calls are billed. With thinking off this can't happen.
7. Laziness on hard items: on ANLI, Haiku answered "neutral" 181–198 times of 300 (gold: 117); only high effort brought it down (163).
8. Thinking off still "thinks" in text sometimes: 9 Sonnet-off answers wrote reasoning in the reply ("Hugh starts with H and ends with h…"),
   6 Haiku-off replies couldn't be parsed (e.g. "I can't tell what you mean by 'a real downer'…"). Counted as wrong.
9. Consistency: the same label in all 3 reps on 96.3% of items with Haiku off vs 90.3% at default (Sonnet 96.7% vs 93.3%).

## Their numbers (not mine)
- AlphaSignal 27 Nov: "disable reasoning mode with enable_thinking=False to get faster, shorter responses for tasks like classification".
- Qwen3.5-9B model card GPQA Diamond: Qwen3.5-9B 81.7, GPT-OSS-120B 80.1, GPT-OSS-20B 71.5 (AlphaSignal printed 71.5 as the 120b score).

## Caveats
- 100 items per set (Opus 50), 3 sets, one prompt. Classification only, not generation or agent work.
- Latency is measured from one cloud server with 8 parallel workers; absolute seconds will differ for you, the ratios are the point.
- Claude, not Qwen: I did not run Qwen3.5-9B (no official build ≤ 6 GB here).
