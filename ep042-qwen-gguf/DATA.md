# EP042 DATA (our runs, 30 Nov 2026 22:05–23:31 UTC)

Machine: Quill cloud box, 4 vCPU (shared host), no GPU. llama-cpp-python 0.3.38, n_threads 4, n_ctx 2048, one model call at a time.
Models: Qwen/Qwen2.5-1.5B-Instruct-GGUF q2_k (752,880,160 B), q4_k_m (1,117,320,736 B), q8_0 (1,894,532,128 B); sha256 verified against the HF API.
Sampling: temperature 0.7, top_p 0.8, top_k 20 (Qwen generation_config), repeat_penalty 1.05 (config says 1.1; irrelevant for 1–10 token answers), seed = rep*100000 + item index.
Raw: lab/results.jsonl (2,700 rows), lab/extract_results.jsonl (450), lab/extract_haiku.jsonl (150), lab/summary.json, lab/analyse.txt.

## 1. Classification (same 300 items + same prompt + same parser as EP041's Claude test), 3 reps → 300 answers per cell
| | SST-2 (2 labels) | banking77 (77) | ANLI R3 (3) | all 900 |
|---|---|---|---|---|
| Q2_K 753 MB | 86.0 [81.7–89.7] | **15.0** [11.3–19.0] | 18.3 | 39.8 |
| Q4_K_M 1.12 GB | **92.3** [89.3–95.0] | 44.7 [39.0–50.3] | 35.0 | 57.3 |
| Q8_0 1.89 GB | 90.0 [86.7–93.0] | 45.7 [39.3–51.3] | 39.7 | 58.4 |
| Claude Haiku 5.5 default (EP041) | 95.0 | 87.0 | 56.0 | 79.3 |
| Claude Haiku 5.5 thinking off (EP041) | 94.3 | 82.0 | 61.3 | 79.2 |
Per-rep spread ≤ 4 points everywhere. Baselines ANLI: random 33.3, always "neutral" 39 (gold 39 neutral / 32 contradiction / 29 entailment). SST-2 majority 56.

- **Made-up labels** (answer not one of the allowed labels): Q2_K 241/900 = **26.8%** (banking77 27.3%, ANLI **52.3%**: "contradicted", "Entail", "entail"…; banking77: "Refused_card_payment" ×16, "Refuse_show_uping", "wrong_amount_of_cash_withd层出不认" (the only CJK output)). Q4_K_M 25/900 = **2.8%** (20 of them "entails"). Q8_0 9/900 = 1.0%.
- Same label in all 3 reps: Q2 58.3% · Q4 80.3% · Q8 87.3% of items. Q4 and Q8 agree on 83.7% of answers; Q2 and Q8 on 42.1%.
- Example banking77-1560 ("…money out of the money machine? I know I used the right PIN.", gold declined_cash_withdrawal): Haiku 3/3 correct; local 9 answers, 0 correct, 8 distinct labels.
- Speed (wall time per answer, median / p90): SST-2 Q4 0.28 / 0.91 s · Q8 0.38 / 1.20 · Q2 0.35 / 0.98; banking77 Q4 0.30 s; ANLI Q4 0.62 s. Haiku (EP041, API) median ~0.8 s. (Local prompt prefix is cached between items; a cold first call with the 77-label prompt took ~5–7 s.)
- Cost: local $0 per call (hardware not counted). Haiku 5.5 default $0.06 per 1,000 calls on this test ($0.04 with thinking off).
- Q4 vs Q8 overall: 57.3 vs 58.4 (−1.1 points, inside the CI); Q4 file 41% smaller. Q2 saves 364 MB vs Q4.

## 2. Structured extraction (lab/extract.py): 50 synthetic customer messages (seeded, ground truth known), JSON with name, order_id, amount, currency, date (YYYY-MM-DD), 3 reps
| | valid JSON | all 5 fields right | fields right |
|---|---|---|---|
| Q2_K | 98.0% | **43.3%** | 78.0% |
| Q4_K_M | 100% | **91.3%** | 98.3% |
| Q8_0 | 100% | **98.0%** | 99.6% |
| Claude Haiku 5.5 (default, API) | 100% | **100%** | 100% ($0.0064 for 150 calls) |
- Q4_K_M: every message without a ¥ sign perfect (105/105); on the 15 ¥ messages (45 answers) it wrote CNY 11 times (¥ is used for both yen and yuan; our ground truth says JPY, so this is partly a judgement call) and missed 2 amounts.
- Q8_0's only misses: one message "¥9,972" read as 9.972 (3/3 reps).
- Q2_K: e.g. name "Order B-84667", CNY for ¥ 34/45, extra keys.
