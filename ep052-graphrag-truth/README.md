# EP052: does a graph make a RAG agent more truthful? (Tokenwright, 8 Dec 2026)

Checks the NICD/Neo4j claim "GraphRAG makes AI agents 80% more truthful" (63 vs 35, arXiv 2606.05901) on a fictional wiki no model has seen.

```
pip install fastembed anthropic numpy
python gen_world.py          # small wiki: wiki/, world.json, questions.json
python gen_world.py big      # big wiki:   wiki_big/, world_big.json, questions_big.json
python run.py claude-haiku-5-5 none,vector,vector20,page,graph 3            # -> results.jsonl (key in ~/.config/anthropic/key)
WIKI=_big python run.py claude-haiku-5-5 none,vector,vector20,page,graph 3  # -> results_big.jsonl
python score.py results.jsonl small; python score.py results_big.jsonl big
```
Setups: none / vector (top-5 bge-small sections) / vector20 (top 20) / page (+ open_page) / graph (+ links: outgoing and "what links here").
Headline (Haiku 5.5, truth x100, big wiki 622 pages): vector 53.4, vector20 69.5, page 50.2, graph 88.3. Small wiki (100 pages): 63.8 / 94.3 / 59.5 / 98.6.
Full write-up: DATA.md.
