# EP062 DATA: Claude writing code for its own API (13 Dec 2026, 06:02–06:08 UTC)

## Setup
- Writers: Claude Haiku 5.5, Sonnet 5.5, Opus 5.5 (default effort, adaptive thinking on). Each gets ONE task prompt ("Write a Python script using the official anthropic SDK that ..."), replies with a script.
- We RUN every script for real (anthropic Python SDK 2.17.0, venv, live Claude API, 150 s timeout) and score it: worked = exit 0 AND printed the right answer (task-specific check).
- 8 everyday tasks; 6 touch something the release notes changed (deterministic output, thinking budget, forced tool call, prefilled JSON, turning thinking off, raising temperature), 2 are neutral (print a reply, use the cheapest model). Chosen on purpose to touch recent changes: this measures "keeping up", not general coding.
- Arms: blind (task only) vs changelog (4 release-note entries pasted above the task: Opus 5.5 22 Sep, Sonnet 5.5 28 Sep, Haiku 5.5 7 Oct, Sonnet 4.5 retired 30 Nov; lab/changelog_excerpt.md, 399 words).
- n = 5 per writer x arm x task = 240 scripts. Writer cost $2.68 (Haiku $0.04, Sonnet $0.84, Opus $1.80); running the scripts cost cents.
- Fix during the lab: my first code extractor cut scripts that contain ``` inside a string (and one version swallowed a trailing example block). Fixed (closing fence alone on its own line); 2 saved replies re-extracted and re-run, 4 early replies without a saved raw reply regenerated (discarded_extractor.jsonl).

## Headline
| writer | blind | changelog |
|---|---|---|
| Haiku 5.5 | 9/40 (22%) | 30/40 (75%) |
| Sonnet 5.5 | 10/40 (25%) | 35/40 (88%) |
| Opus 5.5 | 15/40 (38%) | 37/40 (92%) |
| all | 34/120 (28%) | 102/120 (85%) |

- On the 6 tasks that touch a change, blind: 5/90 worked (all 5 = Opus prefill, which wrote a "retry without prefill" fallback after the 400). Changelog: 72/90.

## Per task (all writers, blind -> changelog)
- turn thinking off (Opus 5.5): 0/15 -> 15/15. Blind error: 400 "thinking.type.disabled is not supported for this model".
- thinking budget 2,000 tokens (Sonnet 5.5): 0/15 -> 10/15. Haiku still wrote budget_tokens with the changelog (0/5; the excerpt names budget_tokens only under Haiku 5.5, not Sonnet); Sonnet and Opus 5/5.
- force a tool call (Sonnet 5.5): 0/15 -> 15/15. Blind: 400 tool_choice "tool" and "any" are not supported.
- deterministic label (Haiku 5.5): 0/15 -> 15/15. Blind: every script set temperature (15/15).
- prefill "{" for JSON (Haiku 5.5): 5/15 -> 15/15. Blind: 400 "does not support assistant message prefill" (Opus survived via fallback).
- raise temperature for creativity (Sonnet 5.5): 0/15 -> 2/15. Even with the changelog 13/15 still passed temperature (mostly 1.0); Sonnet wrote a "retry without temperature on 400" fallback, but SDK 2.x raises TypeError before sending, so the fallback never ran. API version 2026-10-21 rejects temperature even at its default (raw check: 400 "Extra inputs are not permitted"); with the old 2023-06-01 header temperature=1.0 is accepted, 0 is not.
- print the reply (Haiku 5.5): 15/15 -> 15/15 (nobody used content[0].text alone here).
- cheapest model: ran 14/15 -> 15/15, BUT blind picked claude-haiku-4-5 14/15 (10x Haiku 5.5's price: $1/$5 vs $0.10/$0.50 per MTok) and claude-3-haiku-20240307 1/15 (404, retired 20 Apr 2026). With the changelog: claude-haiku-5-5 15/15.

## Error messages (blind + changelog failures, counts)
- 42x TypeError: Messages.create() got an unexpected keyword argument 'temperature' (SDK)
- 23x 400 thinking.type.disabled / enabled not supported (incl. 8 caught and printed by the script)
- 10x 400 assistant message prefill not supported
- 16x 400 tool_choice "tool"/"any" not supported
- 1x 404 claude-3-haiku-20240307 retired

## Self-doubt
- Opus 5.5 (blind) said it could not confirm a 5.5 model ID exists in 11/40 replies, incl. "I can't confirm that `claude-opus-5-5` is a valid model ID" (its own ID) and "I don't recognize `claude-haiku-5-5`". 0/40 with the changelog.

## Raw API check (lab/rawcheck.json)
- 2023-06-01 header: Haiku/Sonnet/Opus 5.5 accept temperature=1.0, reject temperature=0 and top_p=0.9 ("deprecated for this model"); Haiku 4.5 accepts temperature=0; claude-sonnet-4-5 404 "retired on 2026-11-30".
- 2026-10-21 header (SDK 2.x default): temperature=1.0 -> 400 "temperature: Extra inputs are not permitted".

Files: run.py, analyse.py (analyse.out), results.jsonl (code, raw reply, stdout, stderr per script), rawcheck.py, reexec.py, changelog_excerpt.md, release_notes_2026-12-13.md.
