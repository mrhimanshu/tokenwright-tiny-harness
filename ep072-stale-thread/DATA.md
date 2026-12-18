# EP072 DATA: does Claude give the FINAL decision of a long email thread, or a stale one?

Run 18 Dec 2026, ~06:05-06:40 UTC, Anthropic API (SDK 2.17, streaming, effort medium = adaptive thinking on, max_tokens 32000).
Code: world.py (thread generator + grader), run.py (runner), analyse.py (tables -> summary.json), audit.py (per-error message trail).
Raw: results.jsonl (every reply saved). Pilots (discarded, generator v1/v2 had ambiguous wording): pilot*.jsonl.
Spend: $5.84 (guideline ~$5; the extra 8 Sonnet quoted-thread runs at $0.22 each were added to confirm the main finding).

## Task
- A team-offsite email thread (synthetic, seeded). The kickoff mail sets 8 details: offsite date, start time, venue, caterer, budget, headcount, RSVP deadline, booking owner.
- Over the thread the details change in 9 ways: plain update; relative ("moves one week later, same weekday", "Finance cut £900"); chained relative; revert ("Ignore my previous message, we're back to X"); back to the original ("goes back to what it was in the very first email"); unaccepted proposal ("Could we do X instead?"); accepted proposal ("Fine by me, X it is"); conditional ("If finance signs off we switch to X", resolved yes/no 3-8 mails later); typo correction. Plus filler mails and "So to confirm where we are" recaps that later go stale.
- Ask (after the thread): "What are the final agreed details for the team offsite? Reply with exactly these 8 lines". Python grades each line against the simulated truth. A wrong line is "stale" if it is an earlier value of that detail.
- Formats (same threads, same seeds):
  - clean: oldest first, every mail once (40 mails ≈ 5.3k tokens).
  - full (Outlook style): every message of the conversation, newest first, each carrying its own quoted chain below it (40 mails ≈ 110k tokens). In this format, for 94 of 129 changed details (seeds 0-19) an old value appears more often than the final one (median: final value 48 times, most-repeated old value 83 times).
- Excluded fields (all models, all arms): 20 of 160 details at 40 mails (2 of 160 at 12) are ambiguous by construction, listed in make_thread()["ambiguous"]: (A) "the condition wasn't met, so we keep what we had" after another change to that detail landed in between; (B) the same change sentence sent twice word for word (reads like a duplicate email). Found while auditing errors; scores below leave them out.

## Results (40-mail threads unless stated; "all right" = every scored detail correct)

| Model | Format | Threads | All right | Details right | Stale | Other | Median output tokens | Cost per summary |
|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | clean | 20 | 16 | 139/143 | 2 | 2 | 1,777 | $0.0014 |
| Haiku 5.5 | full (quoted) | 20 | 18 | 141/143 | 1 | 1 | 2,262 | $0.012 |
| Sonnet 5.5 | clean | 20 | 19 | 142/143 | 1 | 0 | 102 | $0.014 |
| **Sonnet 5.5** | **full (quoted)** | **12** | **5** | **76/85** | **7** | **2** | **98** | **$0.22** |
| Opus 5.5 | clean | 20 | 20 | 143/143 | 0 | 0 | 511 | $0.032 |
| Opus 5.5 | full (quoted) | 3 | 3 | 20/20 | 0 | 0 | 753 | $0.46 |
| Fable 5.2 | clean | 10 | 10 | 70/70 | 0 | 0 | 509 | $0.058 |
| Haiku 5.5 (12 mails) | clean | 20 | 18 | 157/159 | 1 | 1 | | |
| Haiku 5.5 (12 mails) | full | 20 | 18 | 157/159 | 2 | 0 | | |

- Paired, Sonnet 5.5 on the same 12 threads: clean 11 of 12 all right (84/85 details) vs quoted 5 of 12 (76/85). 9 wrong details vs 1.
- Paired, Haiku 5.5 on the same 20 threads: clean 16 vs quoted 18 all right. The quoted format did not hurt Haiku.
- Sonnet 5.5 wrote ~100 output tokens per answer in both formats (the 8 lines, i.e. it barely thought). Haiku wrote ~1,800-2,300 (thinking), Opus/Fable ~500-750.
- Wrong answers were almost all "stale": an earlier value of that same detail (11 of the 16 wrong details at 40 mails; the other 5 were miscomputed relative dates/amounts or values from nowhere). Not one wrong answer was an unaccepted proposal (0 of 47 proposal-final details).
- By the event that set the final value (all models, 40 mails, scored details): plain update 9 wrong of 274, relative change 4/52 (8%), conditional 2/100, back-to-original 1/50, revert 0/48, accepted proposal 0/39, unaccepted proposal 0/47, kickoff (never changed) 0/131.
- Sonnet quoted-thread errors, e.g. seed 6: "Finance signed off on the offsite date change" (-> Fri 5 Feb) answered Wed 3 Feb (the value before); budget £6,000 after "Finance cut £900" (true £5,100). Seed 9: booking owner changed back to Marco Rossi in mail 30, answered Ben Carter.
- Cost: Sonnet on the quoted thread cost 16x the clean thread ($0.22 vs $0.014) and was less accurate.

## Limits
- Synthetic threads (one topic, 5 people, 40 mails) and one fixed question; real threads are messier in other ways.
- This is the API, not the Outlook add-in: the add-in builds its own prompt, retrieves the thread through Microsoft Graph and cites emails. We can't say what the add-in itself sends.
- n: 20 threads per cheap cell, 12 for Sonnet quoted, 3 for Opus quoted, 10 for Fable clean (cost). Opus/Fable "perfect" means no error seen in these runs.
- Effort medium for all. Sampling parameters can't be set on the 5.5 API, so every run is one sample.
