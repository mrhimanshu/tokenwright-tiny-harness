# EP075: does Claude's dictation cleanup keep what you meant?

Tokenwright episode 75. Anthropic's Quick Write (17 Dec 2026) says "Claude can also tidy up what you said, so 'Let's meet at 3, actually,
make it 4' becomes 'Let's meet at 4.'" Quick Write runs only in the desktop app, so this tests the same job on the API: 59 dictations
(real corrections, lookalikes, questions for a colleague, instructions, hedges, quotes, spelled names), 3 prompts, Claude Haiku/Sonnet/Opus 5.5,
1,770 cleanups, $1.82.

- `items.py`, `items_hard.py`: the dictations + exact checks (must match / must not match)
- `run.py`: `OUT=results.jsonl [SET=hard] python run.py claude-haiku-5-5 5 tidy,guarded,noex`
- `score.py`, `analyse.py`; `DATA.md` = results and limits; `results.jsonl` = every input, output, check, token count, latency

Headline: Sonnet 5.5 and Opus 5.5 made 0 mistakes in 885 cleanups. Haiku 5.5 made 17 in 295 with the Quick-Write-style prompt
(moved "the meeting is at three, actually four people are joining" to four o'clock 5/5, answered "who wrote Pride and Prejudice?" 5/5,
typed its own reasoning into the text). Not the Quick Write app itself.
