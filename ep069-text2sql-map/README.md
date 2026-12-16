Build the databases: `python world.py` (warehouse.db, 233 tables) and `python census.py` (census.db, 264 x 250 columns). Run: `python run.py claude-haiku-5-5 explore,full,search,map 3` and `WORLD=census OUT=census_haiku.jsonl python run.py claude-haiku-5-5 explore,search,map 3` (reads the Anthropic key from ~/.config/anthropic/key), then `python analyse.py` / `python analyse.py census`. Video: Tokenwright EP069.

# EP069 DATA: How should Claude get the schema for Text2SQL? (16 Dec 2026, ~22:35-23:20 UTC)

Claim (Neo4j blog, Mounir Babari, 7 Sep 2026; AlphaSignal sponsor slot 16 Dec): a graph "semantic layer" (Neocarta) that hands the agent only the
relevant tables, columns and join paths cuts Text2SQL tokens "by up to 81%" (278-table Census catalog), 19-54% on a 264-table Databricks catalog.

Harness: lab/run.py (agent loop, 4 arms, scoring), lab/world.py (warehouse), lab/census.py (census), lab/analyse.py. Claude API, default settings, prompt caching on
(system prompt + rolling breakpoint on the last message). Every arm ends with final_answer(sql); we run the SQL and compare with the reference answer
(numbers within 0.5%; a share given as a percent counts).

## The two worlds
- **Warehouse** (like their Databricks case): "Brightline Tools", 233 tables / 3,818 columns in 12 schemas, opaque names (crm_cst_mstr, ops_ord_hdr_v3),
  meaning only in comments, traps: deprecated ops_ord_hdr_v2 (frozen 2025-06-30), stale bi_cst_rev_mth (2025-09), staging table with duplicates,
  two customer backups, archived invoices. Real data: 420 customers, 4,008 orders, 14,075 lines, daily FX for 6 currencies. 12 questions
  (counts, joins of 2-5 tables, FX conversion, margin, "ordered in 2024 but not 2026").
- **Census** (like their BigQuery case): 264 near-identical tables (11 survey years x 1-year/5-year x 12 geography levels) x 250 columns = 66,000 columns.
  Full schema text = 4.5M characters (~1.2M tokens): does not fit in the context window, so no "full" arm. 6 questions (top-5 counties by median
  income, work-from-home share, sum over Ohio counties, rent change 2012 to 2018, count of ZCTAs, food-stamp households).

## Arms
- explore = their baseline: list_schemas, list_tables (names + comments), describe_table (all columns + comments), run_sql.
- full = the whole schema pasted in the (cached) system prompt (~42K tokens for the warehouse) + run_sql.
- search = plain retrieval: keyword (BM25) search returns the top 5 tables with ALL their columns + run_sql.
- map = Neocarta-style: same search, but returns the top 3 tables + foreign-key neighbours, certified join paths, only the matching columns
  (keys and name columns always), and leaves out deprecated/backup/staging tables + run_sql. (Column trimming rule tightened before the census runs:
  keep columns within 1 word of the best match, max 10, plus name columns.)

## Results: warehouse (Haiku 5.5 x3 per question, Sonnet 5.5 x1; 192 runs, $2.22)
| model | arm | n | correct | tokens/question (in+out, mean) | input median | $/question | tool calls | seconds |
|---|---|---|---|---|---|---|---|---|
| Haiku | explore | 36 | 36 | 23,045 | 16,561 | 0.00139 | 10.9 | 9.0 |
| Haiku | full | 36 | 36 | 241,488 | 241,742 | 0.00318 | 3.0 | 7.0 |
| Haiku | search | 36 | 36 | 19,271 | 12,813 | 0.00137 | 5.5 | 7.2 |
| Haiku | map | 36 | 36 | 15,065 | 12,759 | 0.00120 | 5.4 | 7.1 |
| Sonnet | explore | 12 | 12 | 18,580 | 14,874 | 0.02204 | 10.2 | 12.2 |
| Sonnet | full | 12 | 12 | 242,834 | 241,378 | 0.09955 | 3.5 | 9.8 |
| Sonnet | search | 12 | 12 | 19,674 | 14,868 | 0.02285 | 6.3 | 10.6 |
| Sonnet | map | 12 | 12 | 13,393 | 11,536 | 0.01910 | 5.7 | 9.8 |

- **Accuracy: 192/192.** No arm, no model got a single question wrong. No final answer used a deprecated/backup/staging table (0/192); only 3 search runs even looked at one.
- **Paste everything:** ~241K tokens per question, 16x the map (Haiku), 18x (Sonnet), and ~10x exploring. Prompt caching makes it cheaper than the tokens suggest
  (most of it is cache reads at a tenth of the price): Haiku $0.0032 vs map $0.0012 (2.6x), Sonnet $0.0996 vs $0.0191 (5.2x).
- **Map vs explore:** 35% fewer tokens (Haiku), 28% (Sonnet). In money 14% / 13% less. Exploring took ~10-11 tool calls vs ~5.5 with the map.
- **Map vs full:** 94% fewer tokens (both models).

## Results: census (Haiku 5.5 x3 per question, Sonnet 5.5 x1; 72 runs, $1.49)
| model | arm | n | correct | tokens/question (mean) | input median | $/question | tool calls | seconds |
|---|---|---|---|---|---|---|---|---|
| Haiku | explore | 18 | 18 | 87,983 | 90,739 | 0.00329 | 6.1 | 8.5 |
| Haiku | search | 18 | 18* | 244,166 | 231,031 | 0.00953 | 4.7 | 8.2 |
| Haiku | map | 18 | 18 | 15,574 | 11,023 | 0.00117 | 5.5 | 7.6 |
| Sonnet | explore | 6 | 6 | 76,298 | 77,609 | 0.06750 | 5.5 | 11.6 |
| Sonnet | search | 6 | 6 | 117,098 | 117,055 | 0.12560 | 3.3 | 7.9 |
| Sonnet | map | 6 | 6 | 8,998 | 7,660 | 0.01280 | 3.8 | 9.3 |
(* 2 Haiku search answers gave the share as a percent, 17.76 instead of 0.1776: counted correct.)

- **Map vs explore: 82% fewer tokens (Haiku), 88% (Sonnet).** In money 64% / 81% less. Their "up to 81%" shows up here, almost exactly.
- Where exploring spends it: one list_tables call on the acs schema returns 264 table lines (~30,600 characters), one describe_table returns 250 columns (~17,200 characters),
  and that context is re-read on every later turn.
- **Plain search is the worst arm here:** whole 250-column tables, 5 per search: 244K tokens (Haiku), 2.8x exploring. Their own note: plain retrieval is "mainly an accuracy and reliability win, not a clean token cut".
- Still 72/72 correct: Claude found the right table and column every time, whichever way it got the schema.

## Takeaways
1. Never paste a big schema "just in case": 10-18x the tokens for the same answers (caching softens the bill, it doesn't remove it).
2. On a normal legacy warehouse (~16 columns per table) Claude exploring with list/describe tools is already cheap; a map saves about a third of the tokens.
3. On wide, near-identical tables the map is what saves you: 82-88% fewer tokens. It's the column trimming, not the graph: the census has no joins at all.
4. Accuracy didn't move: 264/264. Their accuracy story (gpt-4o-mini 2/4 to 4/4) did not show up on Claude 5.5 with these questions.

## Caveats
- I built both worlds and wrote the questions; real catalogs are messier and real questions vaguer. 18 questions, 264 runs.
- My "map" is a keyword search + foreign-key hop over my own catalog, not Neo4j/Neocarta (no embeddings). It knows which tables are deprecated because I told it.
- Sonnet ran once per question. Costs use the same price table as EP057-EP068 and depend on cache hits (parallel runs write the cache more than a warm production system would).
- Total spend $3.76 incl. smoke tests.
