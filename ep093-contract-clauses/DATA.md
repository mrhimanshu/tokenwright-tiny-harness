# EP093 DATA (28 Dec 2026, 22:10-23:40 UTC)

TinkerBench contract-clauses (public task, repo commit ecfd46f), hidden test 1,223 items (604 with the clause). Score = the task's own clauses/score.py micro F1. Data rebuilt from the official CUAD v1 zip; sha256 of train/dev/test = the task's data.sha256.

## Main table (F1)
| arm | items | precision | recall | F1 | cost per full pass (1,223 items) |
|---|---|---|---|---|---|
| Claude Haiku 5.5 (r0) | 1223 | 0.615 | 0.697 | 0.6537 | $0.78 list / $0.39 batch |
| Claude Haiku 5.5 (r1) | 1223 | 0.615 | 0.701 | 0.6554 | $0.78 list / $0.39 batch |
| Claude Haiku 5.5 (r2) | 1223 | 0.605 | 0.692 | 0.6458 | $0.77 list / $0.39 batch |
| Claude Sonnet 5.6 | 400 (seeded subset) | 0.599 | 0.861 | 0.7062 | $11.87 list (scaled from 400) |
| Claude Opus 5.6 | 400 (seeded subset) | 0.705 | 0.871 | 0.7792 | $21.50 list (scaled from 400) |
| tiny: TF-IDF 1-2 grams + logistic regression per type, sentence pieces | 1223 | 0.692 | 0.628 | 0.6584 | 7.02 s of one CPU core |
| legal-BERT-small 35M cross-encoder, CPU fine-tune (16000 pairs, 1.0 epoch, maxlen 96) | 1223 | 0.503 | 0.520 | 0.5117 | 2251 s CPU (2 threads), train 1954 s |

Same 400 items (precision, recall, F1): tiny [0.695, 0.6026, 0.6455]; haiku [0.5925, 0.7119, 0.6468]; haiku1 [0.584, 0.7318, 0.6496]; haiku2 [0.5936, 0.7219, 0.6515]; sonnet [0.5986, 0.8609, 0.7062]; opus [0.7049, 0.8709, 0.7792]

Tiny model: 365 training contracts (CUAD train minus the 28 dev contracts), 131686 sentence pieces, 181377 features; threshold 0.56 tuned on dev.jsonl (dev F1 0.710); fit 133.9 s, data prep 101.5 s, test 7.02 s (5.74 ms/item).

TinkerBench untrained baselines (their calibration.json, same hidden test): Qwen3.8-27B 0.6668, Inkling-2-Mini 0.6204, Inkling-2-Small:peft:262144 0.6274, Qwen3.6-35B-A3B 0.6482, gpt-oss-120b 0.6301, Qwen3.5-9B 0.6236, NVIDIA-Nemotron-3-Super-120B-A12B-BF16 0.5944, NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16 0.5903, Qwen3.5-4B 0.588

## Learning curve (tiny model, 3 seeds = random contract subsets)
- 18 contracts: F1 [0.368, 0.3358, 0.3347] mean 0.3462
- 36 contracts: F1 [0.4319, 0.4697, 0.4371] mean 0.4462
- 91 contracts: F1 [0.5872, 0.5803, 0.586] mean 0.5845
- 182 contracts: F1 [0.6259, 0.6225, 0.634] mean 0.6275
- 365 contracts: F1 [0.6584] mean 0.6584

## Behaviour (400 items)
- {"tiny": {"neg_items": 201, "quoted_something": 18, "pos_items": 199, "said_none_on_pos": 46}, "haiku": {"neg_items": 201, "quoted_something": 23, "pos_items": 199, "said_none_on_pos": 11}, "sonnet": {"neg_items": 201, "quoted_something": 17, "pos_items": 199, "said_none_on_pos": 10}, "opus": {"neg_items": 201, "quoted_something": 14, "pos_items": 199, "said_none_on_pos": 8}}

## Per type F1 (400 items)
- Affiliate IP License-Licensee: {'tiny': 0.725, 'haiku': 0.841, 'sonnet': 0.608, 'opus': 0.856, 'n': 8}
- Anti-Assignment: {'tiny': 0.774, 'haiku': 0.6, 'sonnet': 0.666, 'opus': 0.785, 'n': 17}
- Audit Rights: {'tiny': 0.688, 'haiku': 0.646, 'sonnet': 0.639, 'opus': 0.73, 'n': 18}
- Cap on Liability: {'tiny': 0.666, 'haiku': 0.703, 'sonnet': 0.743, 'opus': 0.763, 'n': 15}
- Change of Control: {'tiny': 0.327, 'haiku': 0.373, 'sonnet': 0.51, 'opus': 0.588, 'n': 13}
- Competitive Restriction Exception: {'tiny': 0.542, 'haiku': 0.644, 'sonnet': 0.623, 'opus': 0.673, 'n': 14}
- Covenant Not to Sue: {'tiny': 0.763, 'haiku': 0.727, 'sonnet': 0.998, 'opus': 0.983, 'n': 10}
- Exclusivity: {'tiny': 0.578, 'haiku': 0.64, 'sonnet': 0.534, 'opus': 0.771, 'n': 17}
- Expiration Date: {'tiny': 0.613, 'haiku': 0.519, 'sonnet': 0.796, 'opus': 1.0, 'n': 13}
- Governing Law: {'tiny': 0.874, 'haiku': 0.853, 'sonnet': 0.99, 'opus': 1.0, 'n': 18}
- IP Ownership Assignment: {'tiny': 0.756, 'haiku': 0.482, 'sonnet': 0.821, 'opus': 0.792, 'n': 14}
- Insurance: {'tiny': 0.843, 'haiku': 0.785, 'sonnet': 0.938, 'opus': 0.959, 'n': 16}
- Irrevocable or Perpetual License: {'tiny': 0.615, 'haiku': 0.571, 'sonnet': 0.666, 'opus': 0.74, 'n': 10}
- Joint IP Ownership: {'tiny': 0.613, 'haiku': 1.0, 'sonnet': 1.0, 'opus': 1.0, 'n': 5}
- License Grant: {'tiny': 0.688, 'haiku': 0.7, 'sonnet': 0.739, 'opus': 0.783, 'n': 16}
- Liquidated Damages: {'tiny': 0.0, 'haiku': 0.571, 'sonnet': 0.797, 'opus': 0.807, 'n': 8}
- Minimum Commitment: {'tiny': 0.438, 'haiku': 0.41, 'sonnet': 0.577, 'opus': 0.602, 'n': 14}
- No-Solicit of Customers: {'tiny': 0.656, 'haiku': 0.941, 'sonnet': 0.938, 'opus': 0.944, 'n': 4}
- No-Solicit of Employees: {'tiny': 0.851, 'haiku': 0.999, 'sonnet': 0.997, 'opus': 0.999, 'n': 10}
- Non-Compete: {'tiny': 0.363, 'haiku': 0.543, 'sonnet': 0.547, 'opus': 0.772, 'n': 14}
- Non-Disparagement: {'tiny': 0.0, 'haiku': 1.0, 'sonnet': 1.0, 'opus': 0.417, 'n': 6}
- Non-Transferable License: {'tiny': 0.744, 'haiku': 0.66, 'sonnet': 0.719, 'opus': 0.813, 'n': 21}
- Notice to Terminate Renewal: {'tiny': 1.0, 'haiku': 1.0, 'sonnet': 1.0, 'opus': 1.0, 'n': 7}
- Post-Termination Services: {'tiny': 0.557, 'haiku': 0.492, 'sonnet': 0.454, 'opus': 0.544, 'n': 16}
- Renewal Term: {'tiny': 0.845, 'haiku': 0.823, 'sonnet': 0.968, 'opus': 1.0, 'n': 12}
- Revenue/Profit Sharing: {'tiny': 0.558, 'haiku': 0.666, 'sonnet': 0.421, 'opus': 0.522, 'n': 13}
- Right of First Refusal, Offer or Negotiation (ROFR/ROFO/ROFN): {'tiny': 0.289, 'haiku': 0.649, 'sonnet': 0.716, 'opus': 0.669, 'n': 16}
- Termination for Convenience: {'tiny': 0.71, 'haiku': 0.856, 'sonnet': 0.771, 'opus': 0.923, 'n': 14}
- Third Party Beneficiary: {'tiny': 0.917, 'haiku': 0.85, 'sonnet': 0.992, 'opus': 1.0, 'n': 6}
- Uncapped Liability: {'tiny': 0.792, 'haiku': 0.533, 'sonnet': 0.92, 'opus': 0.999, 'n': 16}
- Volume Restriction: {'tiny': 0.247, 'haiku': 0.525, 'sonnet': 0.546, 'opus': 0.597, 'n': 11}
- Warranty Duration: {'tiny': 0.0, 'haiku': 0.5, 'sonnet': 0.5, 'opus': 0.5, 'n': 8}

## Cascade (offline; tiny screens, Claude only where the best sentence prob >= gate)
- opus_s400: alone F1 0.7792 $21.5/pass
  - gate 0.02: calls 93.8%, F1 0.7792, labelled items skipped 0, $20.16/pass
  - gate 0.05: calls 88.2%, F1 0.7758, labelled items skipped 1, $18.98/pass
  - gate 0.1: calls 79.2%, F1 0.7732, labelled items skipped 5, $17.04/pass
  - gate 0.2: calls 65.5%, F1 0.7665, labelled items skipped 15, $14.08/pass
  - gate 0.3: calls 56.8%, F1 0.7501, labelled items skipped 24, $12.2/pass
  - gate 0.4: calls 49.0%, F1 0.7493, labelled items skipped 32, $10.54/pass
  - gate 0.5: calls 44.5%, F1 0.7339, labelled items skipped 42, $9.57/pass
- sonnet_s400: alone F1 0.7062 $11.87/pass
  - gate 0.02: calls 93.8%, F1 0.7062, labelled items skipped 0, $11.13/pass
  - gate 0.05: calls 88.2%, F1 0.703, labelled items skipped 1, $10.48/pass
  - gate 0.1: calls 79.2%, F1 0.6999, labelled items skipped 5, $9.41/pass
  - gate 0.2: calls 65.5%, F1 0.695, labelled items skipped 15, $7.78/pass
  - gate 0.3: calls 56.8%, F1 0.6887, labelled items skipped 24, $6.74/pass
  - gate 0.4: calls 49.0%, F1 0.6928, labelled items skipped 32, $5.82/pass
  - gate 0.5: calls 44.5%, F1 0.6824, labelled items skipped 42, $5.28/pass

## Real-use grid: every section x 32 types of the 28 dev contracts: 4256 pairs, 260 with the clause (6.1%)
- gate 0.05: sent on 70.3% of pairs, keeps 99.2% of labelled pairs
- gate 0.1: sent on 54.8% of pairs, keeps 97.7% of labelled pairs
- gate 0.2: sent on 37.1% of pairs, keeps 93.8% of labelled pairs
- gate 0.3: sent on 28.4% of pairs, keeps 93.5% of labelled pairs

API spend: $6.62 at batch prices ($13.24 list). Models: claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6, Message Batches API, default temperature, no extended thinking, max_tokens 4096 (one Haiku reply per run hit it = unreadable, as the task's rule).

Caveats: one task of 20; Sonnet/Opus on a seeded 400-item subset (random.Random(93)); tiny model is not an LLM fine-tune (TinkerBench agents train LoRAs on Tinker); open-model baselines are TinkerBench's numbers; grid saving is a projection from the filter, not a full Opus run.
