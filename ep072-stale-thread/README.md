# EP072: does Claude give the FINAL decision of a long email thread, or a stale one? (Claude for Outlook's thread summaries, tested)

Claude for Outlook (all paid plans, Dec 2026) summarizes long threads into "decisions made, open items, and who owes what". This tests the model step behind it on the API:
40-email team-offsite threads where 8 details (date, start time, venue, caterer, budget, headcount, RSVP deadline, booking owner) change in 9 ways
(plain update, "one week later", chained changes, take-backs, back to the original, suggestions nobody accepts, accepted suggestions, "if finance signs off" resolved later, typo fixes).
Python simulates the thread and knows the true final plan; Claude answers "What are the final agreed details?" in 8 lines; every line is graded.

Two shapes of the same thread: `clean` (every email once, oldest first, ~5k tokens) and `full` (inbox style: every message newest-first with its own quoted chain, ~110k tokens).

- `world.py`: thread generator (seeded), renderer, parser, grader; `make_thread(seed, n)["ambiguous"]` lists details excluded from scoring.
- `run.py <model> clean|full <n_msgs> <seeds a-b>`: runs and appends to results.jsonl (every reply saved).
- `analyse.py`: tables -> summary.json. `audit.py results.jsonl`: message trail behind every wrong answer.
- `sweep.sh`: the arms as run. `pilot*.jsonl`: discarded pilots from earlier generator versions (ambiguous wording).

Results and caveats: [DATA.md](DATA.md). Video: Tokenwright on YouTube. Key read from ~/.config/anthropic/key.
