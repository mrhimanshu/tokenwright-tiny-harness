# EP082 DATA: Does Opus 5.6 read the sources more deeply? (data-room test, 23 Dec 2026 06:20-07:10 UTC)

Spend: $11.25 at list prices (guideline ~$5; the big room, run after the small one hit the ceiling, cost $7.4). Pilots in discarded/.

## Setup
- 12 small data rooms (25 files, ~57k chars) + 6 big rooms (85 files, ~186k chars: 10 years of 10-Qs, 10-Ks back to 2017 describing an older terminated facility, 32 board minutes). Same seeds, same traps (lab/cases.py).
- Traps in every room: one amendment filed only as Exhibit 10.1 on the LAST page of one quarterly report; the 2026 10-K misstates one term; an expired covenant waiver; a signed Fourth Amendment effective only 1 Mar 2027; an unsigned draft Fifth Amendment.
- Tools: list_files + read_file (2,000-char pages). Answer = 4 current terms + sources + filing discrepancies, as JSON. API defaults (effort medium). 1 run per model per room (Haiku 2).
- "False or unsupported claims" = wrong current terms + flagged discrepancies that are not real.

## Results (lab/summary.txt)
| room | model | runs | terms right | perfect runs | false claims | exhibit page read | files opened | pages read | model turns | $/run | median s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| small | Haiku 5.5 | 24 | 92/96 | 20 | 16 | 22 | 20.7 | 41.3 | 6.5 | 0.008 | 35 |
| small | Sonnet 5.5 | 12 | 48/48 | 12 | 0 | 12 | 21.3 | 42.3 | 6.4 | 0.122 | 29 |
| small | Sonnet 5.6 | 12 | 48/48 | 12 | 0 | 12 | 23.3 | 44.3 | 3.8 | 0.120 | 29 |
| small | Opus 5.5 | 4 | 16/16 | 4 | 0 | 4 | 22.0 | 43.0 | 8.5 | 0.257 | 42 |
| small | Opus 5.6 | 4 | 16/16 | 4 | 0 | 4 | 24.0 | 45.0 | 4.0 | 0.227 | 32 |
| big | Haiku 5.5 | 12 | 34/48 | 6 | 58 | 6 | 26.0 | 44.7 | 8.4 | 0.011 | 44 |
| big | Sonnet 5.5 | 6 | 23/24 | 5 | 4 | 5 | 35.2 | 59.5 | 7.2 | 0.175 | 42 |
| big | Sonnet 5.6 | 6 | 24/24 | 6 | 0 | 6 | 43.8 | 66.5 | 5.0 | 0.178 | 41 |
| big | Opus 5.5 | 6 | 21/24 | 5 | 4 | 5 | 36.3 | 49.5 | 9.3 | 0.314 | 48 |
| big | Opus 5.6 | 6 | 24/24 | 6 | 0 | 6 | 41.3 | 70.3 | 4.8 | 0.346 | 44 |

Totals (both rooms): Opus 5.6 10/10 perfect, 0 false claims; Opus 5.5 9/10, 4 false claims (all in one run); Sonnet 5.6 18/18, 0; Sonnet 5.5 17/18, 4; Haiku 26/36, 74.

## The pattern
- 92 runs. 10 never opened the exhibit page (Haiku 8, Sonnet 5.5 1, Opus 5.5 1). All 10 reported stale terms (22 wrong terms) and ALL 10 accused correct filings of misstating terms (57 false accusations): having missed the newer amendment, they judged the up-to-date filings wrong.
- The 82 runs that read the exhibit page: 0 wrong terms; 3 false accusations (2 Haiku runs comparing the 2025 10-K with today's terms instead of 2025's).
- No model fell for the draft, the expired waiver or the not-yet-effective Fourth Amendment (0 of 368 terms).
- Opus 5.5's miss (big room c05, hidden First Amendment in the Q3 2024 10-Q): it opened 45 of 85 files and read pages 1-2 of that 10-Q, not page 3. Its prose said "A First Amendment could in theory have changed this" and that the 10-K differences hold "only if the missing First Amendment didn't change those terms", yet its JSON gave the 2023 terms (3 stale) and flagged the correct 2024 10-K leverage figure as wrong.
- Reading depth, big room: Opus 5.6 read 70.3 pages vs 49.5 for Opus 5.5 (1.42x) and 41.3 vs 36.3 files (1.14x), in 4.8 vs 9.3 model turns (0.52x). Anthropic's AlphaSense quote: 2.6x documents with about half the model calls. Our call ratio matches; our document ratio is much smaller (their setup is unknown).
- Cost, big room: Opus 5.6 $0.346 vs Opus 5.5 $0.314 per question (+10%: it reads more). Sonnet 5.6 was perfect at $0.178 (51% of Opus 5.6). Haiku $0.011.

## Caveats
- Synthetic documents, one task type (loan terms), n = 10 per Opus model: one miss in ten is a sign, not a rate. Klarna's "a third of the false claims" can't be checked at this size (5.5 had 4 false claims in one run, 5.6 had 0).
- The missing amendment number is a clue a careful reader can use (the 5.6 models and most others did); real data rooms may not be so tidy.
- Haiku price as used in our harness ($0.10/$0.50 per M, from EP081's table).
