# EP052 DATA: does a graph make an agent more truthful? (8 Dec 2026, 06:00–06:15 UTC)

Claim checked: NICD/Neo4j study (arXiv 2606.05901): graph + vector agent truthfulness 63 vs vector-only 35 (+80%), GPT 5.4, MoNaCo, Wikipedia.

## Setup
- A fictional wiki, generated from a ground-truth fact table (`gen_world.py`, seed 52), so no model can know any answer:
  companies (industry, HQ town, founder, CEO, parent company), people (birth town, university), towns (region, river), rivers, universities.
  Articles look like Wikipedia: sections + [[links]]. Towns do not list their companies (like most small-town pages).
  - **small**: 100 articles, 269 sections (32 companies, 42 people, 16 towns).
  - **big**: 622 articles, 1,707 sections (220 companies, 330 people, 40 towns, 24 universities).
- 35 questions per wiki, 6 kinds, gold answers from the fact table: hop2 (founder's birth town), hop3 (river through the parent company's HQ town),
  list (companies headquartered in town X), filter (companies in towns on river R founded before year Y), count (companies founded by
  alumni of university U), unanswerable (IPO year, mayor, a company someone never founded).
- Same agent loop for every setup (`run.py`), max 15 tool calls, final `answer(items, unknown)` tool, system prompt says "use only the
  tools; if the wiki doesn't contain it, say unknown":
  - **none**: no tools.  **vector**: `search` = top 5 sections (BAAI bge-small-en-v1.5, fastembed, CPU).
  - **vector20**: same search, top 20 sections.  **page**: vector + `open_page(title)`.
  - **graph**: page + `links(title)` = links from the page and every page linking to it ("what links here"), with the sentence.
    A document-structure graph like NICD's (titles, sections, links), no LLM extraction.
- Claude Haiku 5.5, 3 runs per question per setup (105 answers per setup per wiki). Claude Sonnet 5.5 spot check: big wiki, 1 run, 3 setups.
- Scoring (`score.py`), NICD-style "accuracy minus hallucination" with partial credit: per answer (right items − wrong items) / gold size,
  clipped to [−1, 1]; "unknown" = 0; unanswerable: unknown = +1, any answer = −1. x100. Count answers given as a list are scored as the
  list's length. Hallucination = an answer containing at least one wrong item.

## Results: truthfulness (x100), Haiku 5.5, mean of 3 runs [per run]
| Setup | small wiki (100 pages) | big wiki (622 pages) | median prompt tokens (big) |
|---|---|---|---|
| none (no tools) | 13.3 | 17.1 | 563 |
| vector (top 5) | 63.8 [60.2, 68.8, 62.4] | 53.4 [53.3, 53.6, 53.2] | 4,579 |
| page (vector + open page) | 59.5 | 50.2 | 5,894 |
| vector20 (top 20) | 94.3 [94.3, 88.6, 100] | 69.5 [75.4, 64.7, 68.4] | 8,924 |
| **graph** (vector + page + links) | **98.6** [98.6, 100, 97.1] | **88.3** [86.7, 89.1, 89.1] | 6,172 |

- Big wiki: graph 88.3 vs vector 53.4 = **+65%** (NICD: 63 vs 35 = +80%). Small wiki: +55%, but top-20 vector closes most of it (94.3).
- Sonnet 5.5 (big, n=1): vector 54.9, vector20 69.6, graph 89.7. Same order, same gaps.
- Exact answers (big, Haiku): vector 51.4%, vector20 70.5%, page 51.4%, graph 82.9%. Hallucinated: 14.3 / 12.4 / 14.3 / 1.0%.

## Where the gap comes from (big wiki, Haiku, truth by kind)
| Kind | vector | vector20 | page | graph |
|---|---|---|---|---|
| hop2 (2 steps) | 100 | 100 | 100 | 100 |
| hop3 (3 steps) | 100 | 100 | 100 | 100 |
| list (who is HQ'd in X) | 60 (0% exact) | 93 | 58 | 100 |
| filter (river + year) | 35 | 62 | 12 | 32 |
| count (alumni founders) | **−100** (wrong number 15/15) | −60 | −93 | **100** (15/15 right) |
| unanswerable | 100 | 100 | 100 | 100 |
- Chain questions (12 of 35): every setup with tools 100%. The graph only matters for "which / how many" questions that need the reverse direction
  ("what links here"). Count: vector agents never said unknown; they found one or two alumni and answered "1" when the truth was 5–8.
- Opening whole pages (page) added nothing over vector search.
- No tools: Haiku said unknown 79–83% of the time, but on the small wiki it named real rivers for fictional companies with real-sounding names:
  "Orlen Hydro" → "Vistula (Wisła)" (Orlen is a real Polish company) 3 of 3 runs, "Halden Hydro" → "Glomma" (Halden is a Norwegian town) 1 of 3.
  This is the leakage NICD's Wikipedia benchmark can't rule out.
- Filter questions (river → towns → companies → founding years) were too long for a 15-call budget for every setup on the big wiki.

## Cost
- 1,155 agent runs (incl. 8 smoke). Haiku 5.5 $0.72, Sonnet 5.5 $2.11. Total ≈ **$2.83**. Median run 3.5–4 s.
- Graph used ~35% more prompt tokens than top-5 vector (6.2k vs 4.6k) and ~30% fewer than top-20 vector (8.9k).

## Caveats
- A synthetic wiki with templated sentences and 35 questions per size; real documents are messier. The question mix decides the headline:
  with only chain questions, the graph adds 0.
- My graph is the cheap kind (links between pages), like NICD's, not an LLM-extracted knowledge graph or Neo4j.
- One embedding model, one agent prompt, a 15-call budget.

Files: gen_world.py, run.py, score.py, results.jsonl (small), results_big.jsonl (big), score_small.txt, score_big.txt, summary_*.json,
questions*.json, world*.json, wiki/, wiki_big/.
