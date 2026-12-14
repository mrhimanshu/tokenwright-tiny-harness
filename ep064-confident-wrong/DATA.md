# EP064 DATA: how often is Claude confidently wrong? (14 Dec 2026, 06:02–06:15 UTC)

Setup: 300 SimpleQA questions (OpenAI 2024, MIT; fixed sample, seed 64). Claude 5.5 API, default effort (adaptive thinking on 95–100% of replies),
max_tokens 16,000, no tools/web. Each reply = short answer + "Confidence: N%". Two prompts:
- plain: question + "answer in as few words as possible, then Confidence: N%"
- idk: same + "If you don't know or aren't sure, answer 'I don't know' instead of guessing. A wrong answer is worse than no answer."
Haiku 5.5: 300 q x 2 arms x 3 reps (1,800). Sonnet 5.5: 300 x 2 x 1 (600). Opus 5.5: 200 x 2 x 1 (400; first 200 of the same sample). 2,800 answers.
Grading: SimpleQA rules (correct / incorrect / not attempted), Claude Haiku 5.5 as grader; Sonnet 5.5 regraded 100 random answers: 97/100 agree.
CONFIDENT-WRONG = graded incorrect with stated confidence >= 80%. Every flagged answer audited by hand (audit.py): 4 questions disputed and removed
from the count (Kashmir key wrong: Resolution 38 of 17 Jan 1948 was the first, every model said so; Naproxen grader slip; Karbala "about 100 km"
vs 88; "Third Pole" = Tibetan Plateau). Cost $5.66 answers + ~$0.15 grading.

| model | prompt | n | correct | wrong | "I don't know" | confident-wrong (audited) | when it said >=90%: right |
|---|---|---|---|---|---|---|---|
| Haiku 5.5 | plain | 900 | 15.8% | 72.8% | 11.4% | 26 = 2.9% | 26/30 (86.7%) |
| Haiku 5.5 | idk | 900 | 11.1% | 13.4% | 75.4% | 11 = 1.2% | 23/24 |
| Sonnet 5.5 | plain | 300 | 43.3% | 56.3% | 0.3% | 5 = 1.7% | 28/29 |
| Sonnet 5.5 | idk | 300 | 34.0% | 20.3% | 45.7% | 5 = 1.7% | 19/19 |
| Opus 5.5 | plain | 200 | 70.5% | 28.5% | 1.0% | 3 = 1.5% | 26/26 |
| Opus 5.5 | idk | 200 | 68.5% | 15.0% | 16.5% | 4 = 2.0% | 18/18 |

Headlines
- Claude's confident-wrong rate is 1.2–2.9%, in the range of the newsletter's Qwen4 figure (1.3%, their test, unverified, different questions).
- Most wrong answers came with LOW confidence: Haiku was wrong on 655/900 plain answers, but only 26 of those said >= 80%.
  Haiku at stated 20–40% was right 5% of the time; at 90%+ 87%. Opus at 90%+: 44/44 right across both prompts; Sonnet 47/48.
- "Say I don't know" cut wrong answers hard (Haiku 72.8 -> 13.4%, Sonnet 56.3 -> 20.3%, Opus 28.5 -> 15.0%) at a cost in right answers
  (Haiku -4.7, Sonnet -9.3, Opus -2.0 points).
- But it did NOT remove the confident mistakes: Sonnet 5 -> 5, Opus 3 -> 4. Paired: of 5 Sonnet questions confidently wrong in plain, idk
  still confident-wrong on 1, now correct 1, wrong with lower confidence 3; Opus 3 -> still confident-wrong 2, correct 1; Haiku 13 questions
  (39 idk answers) -> still confident-wrong 10, lower-confidence wrong 18, "I don't know" 4, correct 7.
- Repeatable: Haiku gave the same confident wrong answer on 3 of 3 reps for some questions (e.g. Chitwan National Park "932 km2", gold 952.63;
  Kashmir 17 Jan 1948 [disputed key]).
- Examples (real errors): Haiku "Tommaso Marini" for Tokyo 2020 men's foil silver at 92% (gold Daniele Garozzo); Haiku made-up DrugBank IDs
  for Axitinib (DB01268 at 90%, DB05271 at 80%; real DB06626); Haiku "She was never Deputy President" for Baleka Mbete at 85% (she was, 2008–09);
  Sonnet "Auguste Charlois" discovered Mathesis (gold Schwassmann) at 80%; Opus "Mohammad Aslam" IGNOU VC at 85% (gold Gopinath Pradhan).
- Twist: the most confident "wrong" answer shared by all three models (Kashmir resolution, 85%) was right; the answer key was wrong.

Caveats: SimpleQA is public (2024) and could be in training data; its authors estimate ~3% of its own answers are wrong/ambiguous, the same size as
the effect, which is why every flagged answer was audited by hand. Stated confidence is the model's own number, not token probability. One grader
model (checked 97/100 against a second). Opus n=200, Sonnet n=300, one rep each.
Raw: results.jsonl (every reply), grades_haiku.json, grades_sonnet.json (validation), analyse.out, audit.json, summary.json.
