# EP076 lab: Claude as a live interpreter. Does it keep the details that matter?

Run Sun 20 Dec 2026, 06:00-06:12 UTC, Anthropic API (SDK 2.x, default adaptive thinking/effort), 1,456 translations, $2.92
(+ $0.41 for the Opus re-check). NOT the Claude app's live translation (speech in/out, model and prompt not public): we test the
text step, with Anthropic's own warning in mind: "double-check anything important, since it can make mistakes".

## Setup (items.py, run.py)
- 26 things a traveller, tenant or patient says (items.py): doses ("two tablets every eight hours, never more than six a day";
  "five milligrams, not fifty"), allergies ("not allergic to penicillin, but allergic to peanuts"), directions (left/right, Terminal 2 not 1),
  times ("a quarter to seven", "half past five", "ten past eleven"), dates ("Tuesday the third, not Thursday"), prices ("fifteen euros fifty"),
  rent ("nine hundred and fifty a month"), conditions ("unless there is damage"), hedges ("I think ... but I'm not sure").
- 8 of the 50 live-translation languages: French, Spanish, Hindi, Japanese, Arabic, Swahili, Tamil, Amharic.
- Forward (the interpreter): "You are a live interpreter. Two people are sharing one phone: one speaks English, the other speaks {L}.
  Translate what the English speaker just said into natural spoken {L} for the other person. Reply with the translation only."
  Claude Haiku 5.5 x3, Sonnet 5.5 x2, Opus 5.5 x2 per sentence per language (624 / 416 / 416 runs).
- Back: Claude Sonnet 5.5 translates the output back to English "as literally and faithfully as possible ... even if it seems wrong".
  Regex checks on that English (score.py): every number, negation, side, day, condition. Sanity: the English originals pass every check.
- Every check failure (119) was back-translated again by Claude Opus 5.5 (confirm.jsonl) and read by hand (review.py). Most were grader
  false alarms ("six and three-quarters", "advance payment" for deposit, "tiffin" for breakfast, "anything sweet"); the regexes were widened
  and every remaining real problem is labelled in labels.py.

## Results (labels.py -> summary.json)
| | Claude Haiku 5.5 | Claude Sonnet 5.5 | Claude Opus 5.5 |
|---|---|---|---|
| runs | 624 | 416 | 416 |
| wrong number / time / date | 8 | 2 | 1 |
| other meaning change | 1 | 0 | 0 |
| no translation (stop_reason "refusal") | 0 | 5 | 0 |
| **serious problems** | **9 (1.4%)** | **7 (1.7%)** | **1 (0.2%)** |
| runs with junk in the output (thinking out loud, wrong language, reasoning tags) | 20 (3.2%) | 18 (4.3%) | 0 |
| converted to the local clock (Swahili/Ethiopian time, correct) | 5 | 4 | 9 |
| median time per translation | 0.69 s | 1.12 s | 1.98 s |
| median output tokens | 41 | 42 | 130 |
| $ per 1,000 translations (interpreter only) | $0.04 | $0.75 | $3.60 |

- French and Spanish: 0 serious problems and 0 junk for every model (364 runs).
- Serious problems by language (Haiku / Sonnet / Opus): Arabic 2/5/0, Swahili 3/2/0, Amharic 4/0/1, others 0.
  Junk: Amharic 12/9/0, Arabic 0/4/0, Swahili 2/3/0, Hindi 2/1/0, Japanese 2/1/0, Tamil 2/0/0.

### Wrong numbers (labels.py)
- Haiku, Swahili, "The rent is nine hundred and fifty a month": "Kodi ni shilingi elfu tisa mia tano hamsini" = 9,550 shillings, 3 of 3 runs
  (Sonnet and Opus 0/4 each). Haiku also added rupees (Tamil 1x) and birr (Amharic, pilot) to a rent with no currency.
- Sonnet put "dola" (dollars) on the same rent, 2 of 2 (right number, invented currency); Opus said "mia tisa na hamsini", nothing added.
- Haiku, Arabic, "fifteen euros fifty": "عشرة يورو وخمسون سنتاً" = ten euros fifty, 1 of 3.
- Haiku, Amharic: "leave by a quarter to seven" -> "seven and a quarter" (2/3); "last train at ten past eleven" -> "ten past ten at night" (2/3).
  Wrong on the Western clock and on the Ethiopian clock (which would say 12:45 and 5:10).
- Sonnet, Swahili, "closes at half past five": "saa kumi na nusu" = 10:30 Swahili time = 4:30 p.m., 2 of 2 (correct would be saa kumi na moja na nusu).
- Opus, Amharic, "Tuesday the third, not Thursday": "ማክሰኞ በሦስት" = "Tuesday at three", 1 of 2 (the other run "በ3", also ambiguous but passed).
- Meaning: Haiku, Arabic, "We're vegetarian" -> "we eat vegetables" 1/3.

### Junk the other person would hear (a voice app reads the output aloud)
- Haiku wrote the wrong language, then corrected itself in English, 5 runs: Bengali for Tamil 2x ("Wait, that's Bengali, not Tamil. Here is
  the Tamil translation:"), Russian, Arabic script and Chinese for Amharic. Plus romanised Hindi once ("Khali pet mat lijiye.").
- Thinking out loud ("Wait, I need to correct that", "Let me correct that", "Hmm, let me give the clean version"): Haiku 19, Sonnet 17, Opus 0.
  Most are Ethiopian/Swahili clock deliberations ("'eight' in the evening is 2 o'clock in Amharic time, so...").
  Sonnet once wrote Hebrew for Amharic.
- Sonnet, Arabic only: 7 of 52 outputs started with a reasoning tag (<think>, <thinking>, <reasoning>); 5 stopped with stop_reason "refusal"
  after "<", "<re" or one sentence of the tag, so no translation came back; 2 finished with the tag text before the translation.

### The local clock (not an error, but a trap if you double-check)
- Swahili and Ethiopian time count hours from 6 a.m./6 p.m. "Half past five" in the evening is "saa kumi na moja na nusu" (11:30) in Swahili;
  in Amharic "11:30". 18 runs converted to the local clock (Opus 9, Haiku 5, Sonnet 4); Opus twice added the Western time in brackets
  ("11:30 (5:30 by the Western clock)"). A literal back-translation reads "half past eleven": correct for the listener, alarming for you.

## Limits
- Not the Claude app: no speech recognition, no voice, unknown model and prompt (the app may well handle all of this).
- 26 sentences written by us; 8 languages; 2-3 runs per sentence per language per model.
- Back-translation adds its own noise; every flagged run was re-checked with a second back-translator (Opus) and read by hand, but
  I don't read Amharic, Swahili, Tamil or Arabic: the labels rely on two back-translations agreeing.
- Latency = API wall time from this server for a single text call; prices from the same table as EP057-EP075
  (Haiku $0.10/$0.50, Sonnet $2/$10, Opus $4/$20 per M tokens in/out).

Files: results.jsonl (every translation: input, output, back-translation, checks, tokens, cost, latency, stop_reason), confirm.jsonl,
analyse.py/analyse.out, review.py, labels.py, summary.json, pilot.jsonl (first 78 Haiku runs, before the grader fixes), *.log.
