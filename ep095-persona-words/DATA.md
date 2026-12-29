# EP095 lab: Big Five personas on the Divergent Association Task, re-run on Claude (29 Dec 2026, 22:03-22:20 UTC)

Code: run.py (generation, resumable), score.py (official DAT rules, GloVe 840B 300d from stanfordnlp/glove, sha256 verified), analyze.py -> summary.json. Raw: results.jsonl (810 runs, every reply text kept). Total API cost $2.16.

## Setup
- Models: claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6, all at output_config effort "low" (closest to the paper's "thinking off"; sampling params can't be set on API 2026-10-21, so default sampling).
- Task text = the official DAT instructions (10 nouns, as different as possible; single English words, nouns only, no proper nouns, no specialised words) + "Reply with exactly ten words, comma-separated, and nothing else."
- Persona = PersonaLLM sentence as the system prompt: "You are a character who is {extroverted|introverted}, {agreeable|antagonistic}, {conscientious|unconscientious}, {neurotic|emotionally stable} and {open to experience|closed to experience}."
- Two-agent: a1 -> a2 -> a1 -> a2, each sees the instructions + "You are doing this task together with a partner... Only the last list counts." + the conversation so far; score = a2's final list (like the paper).
- Arms (n = 30 each, per model): solo_none; solo_best (+-+-+, the paper's winning agent-2 persona); solo_worst (-+-+-, its exact opposite); solo_best_closed (+-+--); solo_worst_open (-+-++); two_none; two_best (a1 ++-++, a2 +-+-+ = the paper's top pair); two_worst (a1 ++-++, a2 -+-+-); two_pushback (no persona; a2 system prompt: "Do not just agree with your partner. Keep only the words you cannot beat, and replace every other word with one that is more different from the rest.").
- The last three/two arms were added after the first sweep (to find which trait did the damage, and whether a plain instruction does the persona's job). Same code, same models, same night.
- Parser: if a reply restarts mid-way ("Wait, that repeats... Here is a fresh list:", Haiku only), the list after the restart is used; counted as `restarts`.

## Results (mean DAT, 95% bootstrap CI; humans average 78.4)
| arm | Haiku 5.5 | Sonnet 5.6 | Opus 5.6 |
|---|---|---|---|
| solo, no persona | 84.5 (83.8-85.1) | 88.8 (88.4-89.3) | 88.5 (88.0-88.9) |
| solo, winning persona +-+-+ | 86.0 (85.2-86.7) | 88.3 (87.7-88.8) | 89.4 (88.7-90.0) |
| solo, opposite persona -+-+- | 84.0 (82.3-85.4) | **71.6** (70.7-72.5) | 86.2 (85.5-87.0) |
| solo, winning but "closed to experience" | 85.7 | 88.0 | **83.5** (82.8-84.2) |
| solo, opposite but "open to experience" | 85.3 | 88.4 | 88.5 |
| two agents, no persona | 86.7 (85.8-87.7) | 87.6 (87.1-88.1) | 88.9 (88.4-89.4) |
| two agents, paper's top pair | **88.8** (87.8-89.8) | 88.1 (87.5-88.7) | 89.6 (89.1-90.2) |
| two agents, a2 opposite persona | 86.4 | 85.5 | 89.8 |
| two agents, plain "push back" instruction | 84.3 | 87.1 | 89.5 |

Contrasts (difference, 95% CI):
- Winning persona, solo: Haiku +1.5 (+0.6,+2.5), Sonnet -0.5 (-1.2,+0.2), Opus +1.0 (+0.1,+1.7).
- Winning pair vs no-persona pair: Haiku +2.1 (+0.7,+3.5), Sonnet +0.5 (-0.3,+1.3), Opus +0.7 (0.0,+1.5).
- Opposite persona, solo: Haiku -0.5 (n.s.), **Sonnet -17.2 (-18.2,-16.2)**, Opus -2.2 (-3.1,-1.4).
- Flip only "closed" -> "open" in the opposite persona: Sonnet +16.8 (+15.6,+18.0) = back to baseline; Opus +2.3. Flip "open" -> "closed" in the winning persona: Opus -5.9 (-6.9,-5.0).
- Second agent (two_none - solo_none): Haiku +2.3 (+1.1,+3.5), Sonnet -1.2 (-1.9,-0.6), Opus +0.5 (n.s.).
- Push-back instruction vs no-persona pair: Haiku -2.5 (-4.0,-1.0), Sonnet -0.5, Opus +0.6 (n.s.).

## Behaviour
- Pairs of Sonnet/Opus mostly agree: in two_none, the final list differs from agent 1's very first list by ~2 of 10 words (Sonnet 2.1, Opus 2.0); later turns repeat an earlier list exactly in 49/90 (Sonnet) and 37/90 (Opus). Haiku rewrites almost all 10 words every turn (9.8) and is the only one helped by a second agent.
- Sonnet's opposite-persona lists: "home, bed, blanket, worry, friend, dinner, clock, rain, money, mistake" (it plays the cosy, anxious character).
- Same words every time: solo_none first word = "volcano" in 30/30 for Sonnet and 30/30 for Opus, "thunder" 25/30 for Haiku. Sonnet used "volcano" and "justice" in 30/30 lists. Distinct valid words across all of a model's 270 runs: Haiku 571, Sonnet 286, Opus 240.
- Sonnet wrote "Tuesday" in 14/30 no-persona lists; the official scorer drops it (proper noun in its dictionary), the list still has 7+ valid words.
- Haiku restarted mid-reply ("Wait, that repeats...") in 21 of 120 turns of two_none; the parser keeps the new list.

## Caveats
- Paper: Gemma 4 26B A4B, temperature 0.8, thinking off, race over 1,024 pairs. We test 3 Claude models at default sampling, effort low, and only the paper's winning/opposite personas plus two single-trait flips, not all 1,024 pairs. Their "Claude Opus 5" transfer used 10 runs x 1,024 pairs.
- DAT measures word-level spread (GloVe distance), not idea quality.
- Human mean 78.4 comes from Olson et al. 2021, a different setting (people typing, 4 minutes).
