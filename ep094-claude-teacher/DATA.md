# EP094 DATA (29 Dec 2026, 06:20-07:10 UTC)

BANKING77 (PolyAI, CC BY 4.0, commit 57ec275): 77 intents, train 10,003, test 3,080 (human labels). Claude labels 25 messages per request (shuffled, seed 94) with the 77 intent names; Message Batches API. Students see ONLY the train texts + one label source. Every score = accuracy against the human test labels.

## Teachers on the test set (3 runs each)
- haiku: 0.8000, 0.7971, 0.7990 (mean 0.7987); cost per 3,080 at list $0.094. Train labels: agree with humans 0.7703; labelling 10,003 cost $0.31 list / $0.16 batch
- opus: 0.8935, 0.8925, 0.8938 (mean 0.8933); cost per 3,080 at list $1.409. Train labels: agree with humans 0.8796; labelling 10,003 cost $4.89 list / $2.44 batch
- Opus runs gave the identical label on 3015/3080 items; wrong in all 3 runs: 305 (286 with the same wrong label every time).

## Students trained on ALL 10,003 (accuracy, agreement with the Opus/Haiku test answers, share of the teacher's wrong answers copied exactly)
| student | labels | acc | agree Opus | agree Haiku | copies Opus mistakes (of 328) | copies Haiku mistakes (of 616) | fit s | predict 3,080 s | head size |
|---|---|---|---|---|---|---|---|---|---|
| tfidf | human | 0.9153 | 0.8646 | 0.7870 | 0.174 | 0.107 | 22.9 | 0.187 | 24088 KB |
| tfidf | haiku | 0.7769 | 0.8266 | 0.8565 | 0.598 | 0.596 | 22.3 | 0.227 | 24087 KB |
| tfidf | opus | 0.8675 | 0.9071 | 0.8227 | 0.579 | 0.292 | 16.8 | 0.264 | 24088 KB |
| minilm | human | 0.9325 | 0.8912 | 0.8010 | 0.250 | 0.120 | 3.2 | 0.003 | 134 KB |
| minilm | haiku | 0.7932 | 0.8506 | 0.8831 | 0.652 | 0.641 | 6.6 | 0.003 | 134 KB |
| minilm | opus | 0.8808 | 0.9263 | 0.8312 | 0.646 | 0.299 | 8.0 | 0.003 | 134 KB |

MiniLM encoding on this CPU: train 10,003 in 31.3 s, test 3,080 in 8.5 s (encoder ~90 MB, 22M params, frozen).

## Label-budget curve (3 seeds = random subsets; 'all' = 1 run)
- tfidf_human: 250: 0.4511 [0.461, 0.472, 0.419]; 1000: 0.7354 [0.731, 0.744, 0.731]; 2500: 0.8498 [0.855, 0.850, 0.844]; all: 0.9153 [0.915]
- tfidf_haiku: 250: 0.4130 [0.389, 0.445, 0.405]; 1000: 0.6500 [0.645, 0.659, 0.646]; 2500: 0.7398 [0.733, 0.744, 0.743]; all: 0.7769 [0.777]
- tfidf_opus: 250: 0.4455 [0.444, 0.468, 0.425]; 1000: 0.7089 [0.708, 0.713, 0.705]; 2500: 0.8105 [0.815, 0.806, 0.810]; all: 0.8675 [0.868]
- minilm_human: 250: 0.6131 [0.602, 0.631, 0.606]; 1000: 0.8408 [0.840, 0.842, 0.841]; 2500: 0.9006 [0.904, 0.902, 0.896]; all: 0.9325 [0.932]
- minilm_haiku: 250: 0.5583 [0.534, 0.589, 0.552]; 1000: 0.7458 [0.734, 0.752, 0.752]; 2500: 0.7772 [0.772, 0.778, 0.782]; all: 0.7932 [0.793]
- minilm_opus: 250: 0.6133 [0.601, 0.631, 0.608]; 1000: 0.8133 [0.810, 0.816, 0.814]; 2500: 0.8583 [0.863, 0.854, 0.859]; all: 0.8808 [0.881]

## Opus labels + k human-fixed labels (MiniLM student, 3 seeds)
- k=250, human weight 1: mean 0.8829 [0.8838, 0.8834, 0.8815]
- k=250, human weight 5: mean 0.8837 [0.8844, 0.8834, 0.8831]
- k=1000, human weight 1: mean 0.8883 [0.8893, 0.8883, 0.8873]
- k=1000, human weight 5: mean 0.8903 [0.8938, 0.8909, 0.8860]
- k=2500, human weight 1: mean 0.8950 [0.8951, 0.8974, 0.8925]
- k=2500, human weight 5: mean 0.9018 [0.9039, 0.9049, 0.8968]
- For comparison: 2,500 human labels alone (MiniLM) 0.9006 mean.

## Opus's most common disagreements with the human labels (same wrong label in all 3 runs)
- human top_up_by_bank_transfer_charge -> Opus transfer_fee_charged: 11
- human beneficiary_not_allowed -> Opus failed_transfer: 10
- human card_payment_not_recognised -> Opus compromised_card: 9
- human direct_debit_payment_not_recognised -> Opus card_payment_not_recognised: 9
- human declined_transfer -> Opus declined_card_payment: 9
- human card_delivery_estimate -> Opus card_arrival: 8
- human topping_up_by_card -> Opus pending_top_up: 7
- human wrong_exchange_rate_for_cash_withdrawal -> Opus cash_withdrawal_charge: 7
- human balance_not_updated_after_bank_transfer -> Opus transfer_timing: 7
- human fiat_currency_support -> Opus exchange_via_app: 6
- human pending_transfer -> Opus transfer_timing: 6
- human transfer_not_received_by_recipient -> Opus transfer_timing: 5

The Opus-taught student repeated 200 of these 286 consistent Opus mistakes exactly.
Read 40 of them by hand: most follow the dataset's own conventions (e.g. 'what's the fee for a transfer?' is labelled top_up_by_bank_transfer_charge; Opus says transfer_fee_charged); about 1 in 8 look like human labelling slips ('what is the charges for new card?' labelled contactless_not_working).

## Spend
Claude batch total ~ $4.9 (Opus train $2.44, Opus test 3 x $0.70, Haiku train+test $0.30, pilots ~$0.03).
