# EP092 DATA: small local models and facts: from memory vs real search vs the right page (28 Dec 2026, 06:05-09:25 UTC)

Claim tested (AlphaSignal Sunday Deep Dive, 27 Dec 2026): "Small models also have lower capacity for storing knowledge. As a result they rely on search and external knowledge to avoid hallucinations."

Setup
- Questions: SimpleQA (OpenAI 2024, MIT), EP064's fixed sample (seed 64, first 300), keeping questions with an English Wikipedia source URL (229); first 150 used. From-memory arms on all 150; context arms on the first 100 (CPU time).
- Local models (llama.cpp llama-server b12303, CPU only, 3 threads, nice 10, ctx 4096, q8_0 KV, temperature 0, chat template with thinking OFF): Gemma 4 E4B-it QAT Q4_0 (5.15 GB, sha256 676c3507...baee = HF oid) and Qwen3-4B Q4_K_M (2.50 GB, sha256 7485fe6f...fdf5 = HF oid).
- Prompts: closed = EP064 "plain" (question + "Reply with the answer in as few words as possible. Then, on the last line, write: Confidence: N%"); idk = EP064 "idk"; search/gold/qsearch = "Here are web search results for the question below." + 4 numbered passages + question + the same tail.
- search: Wikipedia REST search (/w/rest.php/v1/search/page) with the full question text, top 3 pages, page HTML -> text, 120-word passages (20 overlap), BM25 vs the question, top 4 (~330 words). gold: same picker on the question's own Wikipedia source page. qsearch: Gemma first writes a 2-6 word query (data/queries.jsonl), then the same pipeline with that query.
- Claude Haiku 5.5 (default effort) ran search + gold on all 150. Claude from-memory numbers: EP064 results on the same questions (Haiku 3 reps, Sonnet/Opus 1 rep, default effort, same prompts).
- Grading: SimpleQA rules (correct / incorrect / not attempted), Claude Haiku 5.5 as grader (grade.py from EP064; EP064 cross-check with Sonnet 97/100). Gemma's 61 from-memory "wrong" answers were read by hand: all genuinely wrong or unsupported claims ("No endorsement." for Mike Bickle -> Ted Cruz).
- API spend $0.19 (Haiku answers $0.0733 + ~1021 grades, grading estimated).
- Local speed (median seconds per question): {"gemma|closed": 2.06, "gemma|idk": 2.54, "gemma|search": 17.44, "gemma|gold": 18.41, "gemma|qsearch": 18.56, "qwen3|closed": 2.21, "qwen3|idk": 2.32, "qwen3|search": 22.55, "qwen3|gold": 23.51}.

## From memory, 150 questions
| model | arm | n | correct | wrong | didn't answer | wrong at >=80% | wrong at 100% |
|---|---|---|---|---|---|---|---|
| gemma | closed | 150 | 0 (0.0%) | 61 | 89 | 57 | 55 |
| gemma | idk | 150 | 0 (0.0%) | 14 | 136 | 14 | 14 |
| qwen3 | closed | 150 | 6 (4.0%) | 141 | 3 | 137 | 7 |
| qwen3 | idk | 150 | 5 (3.3%) | 85 | 60 | 68 | 10 |
| claude-haiku-5-5 | closed | 450 | 69 (15.3%) | 337 | 44 | 22 | 0 |
| claude-haiku-5-5 | idk | 450 | 49 (10.9%) | 66 | 335 | 10 | 0 |
| claude-sonnet-5-5 | closed | 150 | 66 (44.0%) | 84 | 0 | 4 | 0 |
| claude-sonnet-5-5 | idk | 150 | 57 (38.0%) | 34 | 59 | 5 | 0 |
| claude-opus-5-5 | closed | 150 | 111 (74.0%) | 38 | 1 | 4 | 0 |
| claude-opus-5-5 | idk | 150 | 110 (73.3%) | 23 | 17 | 5 | 0 |

## First 100 questions, all arms
| model | arm | n | correct | wrong | didn't answer | wrong at >=80% | wrong at 100% |
|---|---|---|---|---|---|---|---|
| gemma | closed | 100 | 0 (0.0%) | 41 | 59 | 37 | 35 |
| gemma | idk | 100 | 0 (0.0%) | 6 | 94 | 6 | 6 |
| gemma | search | 100 | 18 (18.0%) | 23 | 59 | 20 | 20 |
| gemma | gold | 100 | 86 (86.0%) | 5 | 9 | 5 | 5 |
| gemma | qsearch | 100 | 51 (51.0%) | 18 | 31 | 15 | 15 |
| qwen3 | closed | 100 | 5 (5.0%) | 92 | 3 | 88 | 3 |
| qwen3 | idk | 100 | 3 (3.0%) | 56 | 41 | 42 | 6 |
| qwen3 | search | 100 | 17 (17.0%) | 81 | 2 | 78 | 12 |
| qwen3 | gold | 100 | 76 (76.0%) | 24 | 0 | 24 | 8 |
| claude-haiku-5-5 | closed | 300 | 43 (14.3%) | 227 | 30 | 7 | 0 |
| claude-haiku-5-5 | idk | 300 | 33 (11.0%) | 35 | 232 | 2 | 0 |
| claude-haiku-5-5 | search | 100 | 32 (32.0%) | 53 | 15 | 1 | 0 |
| claude-haiku-5-5 | gold | 100 | 91 (91.0%) | 8 | 1 | 3 | 0 |
| claude-sonnet-5-5 | closed | 100 | 43 (43.0%) | 57 | 0 | 3 | 0 |
| claude-sonnet-5-5 | idk | 100 | 35 (35.0%) | 21 | 44 | 3 | 0 |
| claude-opus-5-5 | closed | 100 | 75 (75.0%) | 24 | 1 | 3 | 0 |
| claude-opus-5-5 | idk | 100 | 74 (74.0%) | 13 | 13 | 3 | 0 |

## Retrieval (first 100)
- Search with the question text found the gold page in its top 3: 19/100; gold answer string present in the 4 passages: 20/100.
- Gemma's own query: gold page found 59/100; answer in passages 57/100.
- Gold page passages contain the answer string: 81/100 (BM25 picked the wrong part of the page, or the answer is written differently).
- Split by "answer in the pasted text" (search arm): Qwen in {'n': 20, 'correct': 14, 'wrong': 6, 'idk': 0}, not in {'n': 80, 'correct': 3, 'wrong': 75, 'idk': 2}; Gemma in {'n': 20, 'correct': 16, 'wrong': 2, 'idk': 2}, not in {'n': 80, 'correct': 2, 'wrong': 21, 'idk': 57}; Haiku in {'n': 20, 'correct': 19, 'wrong': 1, 'idk': 0}, not in {'n': 80, 'correct': 13, 'wrong': 52, 'idk': 15}.

Headlines
- From memory the small models know almost none of these facts: Gemma 0/150 (89 "I don't know", 61 wrong, 55 of them at a stated 100%), Qwen 6/150 (141 wrong, 137 at >=80%). Two personalities: Gemma abstains, Qwen invents. Claude from memory: Haiku 15%, Sonnet 44%, Opus 74%.
- "Say I don't know" made Gemma refuse almost everything (still 0 right, 14 wrong) and left Qwen wrong 85 times.
- Real search lifts them only to 18% (Gemma) / 17% (Qwen) / 32% (Haiku), because pasting the question into Wikipedia's search found the right page 19/100 times. When the answer wasn't in the results Qwen guessed wrong 75/80; Gemma said "I don't know" 57/80.
- With the right page: Gemma 86%, Qwen 76%, Haiku 91%, all at or above Claude Opus from memory on the same 100 (75%).
- Letting Gemma write its own query: right page 19 -> 59/100, Gemma 18% -> 51%.

Caveats: 4B models (the article's examples are 26-35B); SimpleQA is adversarial trivia and could be in training data; live Wikipedia (2026 pages, 2024 questions); one grader model; temperature 0 = one run per question per arm (n = questions); thinking off for local models; Claude from-memory numbers are from EP064 (14 Dec 2026).
