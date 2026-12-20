# EP076: Claude as a live interpreter. Does it keep the details that matter?

Tokenwright episode 76. Anthropic launched live translation in the Claude app (17 Dec 2026) and says "double-check anything important,
since it can make mistakes". The app's model and prompt aren't public, so this tests the text step on the API: 26 things a traveller,
tenant or patient says (doses, allergies, directions, times, prices, rent), 8 languages (French, Spanish, Hindi, Japanese, Arabic,
Swahili, Tamil, Amharic), Claude Haiku/Sonnet/Opus 5.5, 1,456 translations, each translated back to English by Sonnet 5.5 and checked
with regexes; every failure re-checked with an Opus back-translation and read by hand. About $3.30.

- `items.py`: sentences + checks (+ `LOCAL`: Swahili/Ethiopian clock alternatives)
- `run.py`: `OUT=results.jsonl python run.py claude-haiku-5-5 3 [langs] [ids]`
- `score.py`, `analyse.py`, `confirm.py` (Opus re-check), `review.py` (prints every failure), `labels.py` (final labels -> `summary.json`)
- `DATA.md` = results and limits; `results.jsonl` = every input, translation, back-translation, check, tokens, latency, stop_reason

Headline: French and Spanish 0 serious mistakes. Serious problems: Haiku 9/624 (Swahili "950 a month" -> 9,550 shillings 3/3),
Sonnet 7/416 (5 Arabic answers stopped with stop_reason "refusal" after starting a reasoning tag), Opus 1/416. Haiku wrote the wrong
language and corrected itself in English inside the answer ("Wait, that's Bengali, not Tamil"). 18 translations switched to the local
6-o'clock-based clock (correct, but alarming when translated back). Not the Claude app itself.
