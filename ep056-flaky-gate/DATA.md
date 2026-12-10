# EP056 DATA: re-run the same Claude agent, unchanged. How often does a "passed last time, fails now" release gate fail it? (my runs, 10 Dec 2026, 06:04–06:12 UTC)

Setup (lab/): a refund-desk agent for a fake shop ("Northwind Goods") on the Messages API. 6 strict tools: get_order, get_customer,
issue_refund, issue_store_credit, escalate_to_human, deny_request (the first action tool ends the case). System prompt = 9-rule
refund policy (windows, gold tier 45 days, 15% restocking fee on opened electronics, store credit days 31–60, final sale, damaged/wrong
item refund incl. shipping within 90 days, escalate over $500 or >3 refunds in 90 days), today = 2026-12-10. 30 test cases
(lab/cases.py): 15 clear, 15 borderline/trap (day 30 vs 31, gold day 44/45/46, $493 vs $580, a customer who falsely claims gold, final-sale
wrong item…). Expected answer computed in code from the policy; pass = right action AND amount to the cent. Code evaluator, no LLM judge.
Effort medium on both models, prompt caching on. One "run" = all 30 cases once (the unit a CI gate sees).
Gate rule (from AWS's CloudWatch Omni agent experiments, 1 Dec 2026): a run fails if any case that passed on the last passing run now fails.
Temperature: the API rejects it (400 "temperature: Extra inputs are not permitted" on Haiku 5.5 and Sonnet 5.5; SDK 2.17 has no argument), lab/temp_check.json.
Total API spend: $1.54 (1,200 case runs). Raw: results.jsonl. Analysis: analyse.py -> summary.json.

## Same agent, no changes
- Claude Haiku 5.5, 20 runs x 30 cases: scores 29, 29, 30, 29, 30, 30, 29, 29, 30, 30, 30, 30, 30, 30, 30, 30, 29, 30, 30, 29 (mean 29.65 = 98.8%).
  28 of 30 cases passed 20 of 20. Two flaky cases:
  - c13 (final-sale speaker, dead on arrival, $79.99 + $5.99 shipping = $85.98): refunded $85.97 in 5 of 20 runs, while its own reason text
    says "$79.99 plus shipping $5.99". A one-cent slip.
  - c25 (clearance bulbs, wrong item sent): escalated to a human in 2 of 20 runs ("the record can't confirm a wrong item"); expected refund $65.
    Defensible judgment, but the test says refund: still a red test.
  - $0.010 per 30-case run, median 3 turns and 3.6 s per case.
- The gate, runs in the order they ran: 5 of 19 failed. Any two runs as baseline -> candidate: 29.2% fail. Random orderings (2,000): 34.6%.
- Claude Sonnet 5.5, 10 runs: mean 29.7. Flaky: c09 (wrong phone case: refunded $25.00 without the $3.50 shipping in 2 of 10, "records don't
  confirm a wrong item"), c19 (gold, delivered 25 Oct = day 46: counted as day 45 and refunded instead of store credit, 1 of 10).
  Gate: 1 of 9 in order; pairwise 27.8%; random order 29.5%. $0.124 per run (12x Haiku).

## A real regression
- v2 prompt = the same prompt with rule 2 (gold 45-day window) deleted in a "cleanup". Expected answers stay the business rules (v1).
- Haiku v2, 10 runs: 28, 27, 28, 28, 28, 27, 28, 28, 28, 28 (mean 27.8). c18 (gold, opened tablet, day 44, $357 refund) and c29 (gold, e-reader,
  day 45, $127.50 refund) fail 10 of 10: the agent gives store credit.
- Single-run gate catches it in 100% of baseline/candidate pairs, but the same gate also fails 29% of unchanged runs.
- My own mistake first: I scored v2 against expected answers worked out from the v2 policy. Then v2 scored 29.8, higher than v1. When the
  expected answers come from the same prompt you edited, a regression is invisible.

## The fix (Monte Carlo, 2,000 draws; baseline = 10 Haiku v1 runs, candidate = k other runs)
Flag a case only if it passed >= 80% of the baseline AND
| k reruns per case | rule | false alarm (unchanged agent) | catches the real regression |
|---|---|---|---|
| 1 | fails | 24.8% | 100% |
| 3 | fails a majority (2+ of 3) | 13.1% | 100% |
| 3 | fails all 3 | 0.6% | 100% |
| 5 | fails all 5 | 0.0% | 100% |
Cost of k = 3 with Haiku: about 3 cents per gate run instead of 1.

## Caveats
- One synthetic agent, 30 cases, one prompt wording; flakiness depends on the cases (our 28 stable cases include many traps).
- The v2 regression breaks a case every single time; a regression that only lowers a case from 100% to 60% needs more reruns to see.
- n = 20 runs (Haiku v1), 10 (Haiku v2, Sonnet v1). Machine load doesn't matter here (API-bound).
- Not AWS's product: I reproduced the rule as worded in the AWS announcement; CloudWatch Omni may offer other rule types.
