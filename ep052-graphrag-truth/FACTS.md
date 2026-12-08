# EP052 FACTS: "GraphRAG makes AI agents 80% more truthful"

Checked 8 Dec 2026, 06:00–06:20 UTC (morning run).

## The story
- AlphaSignal Mon 7 Dec 2026 (14:13 UTC), sponsor block "Presented by Neo4j": "GraphRAG Makes AI Agents 80% More Truthful.
  In a benchmark from the National Innovation Centre for Data, graph plus vector RAG scored 63 on truthfulness vs. 35 for
  vector-only RAG. With GraphRAG on Neo4j AuraDB, agents can retrieve how facts are connected, not just find similar text."
  (Sponsored placement, not editorial.)

## Primary sources
- Paper: Wedge, Stutter, Dixon, Cała, "Reducing Hallucinations in Complex Question Answering using Simple Graph-based
  Retrieval-Augmented Generation (long version)", arXiv 2606.05901, v1 4 Jun 2026, v2 22 Jul 2026.
  Abstract: lightweight graph, simple schema; agentic system with vector search + graph query tools over a curated subset of
  English Wikipedia; questions from MoNaCo; graph tools raise precision/recall of factual correctness, roughly halve hallucinated
  answers, highest fine-grained truthfulness of 3 scenarios, modest extra token use.
- NICD (Newcastle University) Knowledge Hub, 22 Jul 2026, "Graph-Powered AI Reduces Hallucinations and Boosts Answer Accuracy":
  funded by Neo4j, run by NICD; 510 complex questions; LLM GPT 5.4; three setups: vector agentic RAG, graph-enhanced agentic
  RAG (semantic search + document-structure graph tools), standalone LLM with no retrieval; truthfulness ~80% higher; answer
  rate 29% -> ~66%. Caveats on the page: one dataset, one LLM; graph built automatically from document structure (titles,
  sections, paragraphs, links), not hand-curated.
- Neo4j blog, Jim Webber (Chief Scientist), 22 Jul 2026, "Independent study: GraphRAG makes AI agents 80% more truthful":
  truthfulness vector 35 vs graph 63; precision 0.18 vs 0.38; recall 0.15 vs 0.35; vector-only attempted 28.9% of the
  complex questions, GraphRAG answered 65.3%. Truthfulness = accuracy minus hallucination, fine-grained with partial credit.
  Graph = Wikipedia titles + sections + links between articles. Whitepaper: neo4j.com/whitepapers/nicd-reducing-hallucinations-graphrag/
- Secondary (search summary, Diginomica interview / Neo4j posts): on some metrics the no-retrieval model scored highest,
  because the benchmark is Wikipedia, which is in the model's training data. (Not on the NICD page itself: say "reported".)

## What that means for our test
- Their "graph" is not an LLM-extracted knowledge graph: it is the document structure (pages, sections, links). Cheap to build.
- Their numbers are on Wikipedia, which models have memorised. We use a fictional wiki so the model cannot know any answer.
- These aren't our numbers: 63 vs 35 is theirs (GPT 5.4, MoNaCo, 510 questions).

## Competition (youtube_search "GraphRAG vs vector RAG", since 1 Dec 2026)
- 15+ videos (explainers; a few small hands-on: Johannes Rabauer 12 questions Neo4j vs vector, Data for AI local scorecard,
  Joyjeet Majumdar NetworkX multi-hop). None checks the 63 vs 35 claim, none uses a no-leak corpus, none splits
  "the graph" from "just reading whole pages". That split is our angle.
