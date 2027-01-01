# EP100 DATA: does a big pile of skills make Claude skip the one it needs?

Run 1 Jan 2027 UTC. 4,350 API calls, Claude API $13.41 at list prices (Haiku 5.5 $0.10/$0.50, Sonnet 5.6 $2/$10, Opus 5.6 $4/$20 per M tokens; cache reads 10%, writes 125%).
Setup: Claude Code style. One `Skill` tool whose description lists the installed skills (`- name: description`); system prompt: invoke the matching skill before doing anything else, otherwise just answer. Effort low. One user message, one reply; we score the first Skill call.
Library: 599 skills in 120 work areas (5 related skills per area, one area has 4), written by Claude Sonnet 5.6 (lab/library.json, ~120k characters). 60 requests each need one specific skill (one random skill in 60 areas), 15 requests need no skill.
Request styles: detailed (1-3 sentences with file names and numbers) and terse (3-9 words, how people type: 'my build won't fit in flash, help shrink').
Libraries: n3 = the right skill + 2 random skills from other areas; sib5 = the right skill + its 4 siblings from the same area; n60 = the 60 target skills; n200 = those 60 + 140 others; n599 = everything. 3 reps = 3 different random orders (n3/sib5: different random picks).

| model | style | library | reps | right skill | no skill used | sibling skill | other skill | used a skill on a no-skill request | input tokens/call | $/call | s/call |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Haiku 5.5 | detailed | n3 | 3 | 180/180 (100.0%) | 0 | 0 | 0 | 0/45 | 739 | 0.0001 | 0.78 |
| Haiku 5.5 | detailed | sib5 | 3 | 180/180 (100.0%) | 0 | 0 | 0 | 0/45 | 877 | 0.0001 | 0.81 |
| Haiku 5.5 | detailed | n60 | 3 | 179/180 (99.4%) | 1 | 0 | 0 | 0/45 | 4,646 | 0.0001 | 0.79 |
| Haiku 5.5 | detailed | n200 | 3 | 179/180 (99.4%) | 0 | 0 | 1 | 0/45 | 14,295 | 0.0002 | 0.79 |
| Haiku 5.5 | detailed | n599 | 3 | 176/180 (97.8%) | 4 | 0 | 0 | 0/45 | 41,846 | 0.0005 | 1.29 |
| Haiku 5.5 | terse | n3 | 3 | 177/180 (98.3%) | 3 | 0 | 0 | 0/45 | 697 | 0.0001 | 0.84 |
| Haiku 5.5 | terse | sib5 | 3 | 179/180 (99.4%) | 0 | 1 | 0 | 0/45 | 836 | 0.0001 | 0.88 |
| Haiku 5.5 | terse | n60 | 3 | 165/180 (91.7%) | 15 | 0 | 0 | 0/45 | 4,605 | 0.0002 | 1.09 |
| Haiku 5.5 | terse | n200 | 3 | 155/180 (86.1%) | 20 | 2 | 3 | 0/45 | 14,254 | 0.0003 | 1.18 |
| Haiku 5.5 | terse | n599 | 3 | 140/180 (77.8%) | 34 | 3 | 3 | 0/45 | 41,805 | 0.0006 | 1.92 |
| Sonnet 5.6 | detailed | n3 | 3 | 180/180 (100.0%) | 0 | 0 | 0 | 0/45 | 738 | 0.0013 | 0.97 |
| Sonnet 5.6 | detailed | n599 | 1 | 59/60 (98.3%) | 0 | 0 | 1 | 0/15 | 41,845 | 0.0094 | 1.08 |
| Sonnet 5.6 | terse | n3 | 3 | 177/180 (98.3%) | 3 | 0 | 0 | 0/45 | 696 | 0.0023 | 0.99 |
| Sonnet 5.6 | terse | sib5 | 3 | 180/180 (100.0%) | 0 | 0 | 0 | 0/45 | 835 | 0.0026 | 0.96 |
| Sonnet 5.6 | terse | n60 | 3 | 177/180 (98.3%) | 3 | 0 | 0 | 0/45 | 4,604 | 0.0020 | 1.0 |
| Sonnet 5.6 | terse | n200 | 3 | 172/180 (95.6%) | 3 | 0 | 5 | 0/45 | 14,253 | 0.0043 | 1.0 |
| Sonnet 5.6 | terse | n599 | 3 | 167/180 (92.8%) | 1 | 1 | 11 | 0/45 | 41,804 | 0.0107 | 1.17 |
| Opus 5.6 | terse | n3 | 3 | 177/180 (98.3%) | 3 | 0 | 0 | 0/45 | 696 | 0.0048 | 1.51 |
| Opus 5.6 | terse | n60 | 3 | 179/180 (99.4%) | 1 | 0 | 0 | 0/45 | 4,604 | 0.0043 | 1.53 |
| Opus 5.6 | terse | n599 | 3 | 171/180 (95.0%) | 1 | 2 | 6 | 0/45 | 41,804 | 0.0219 | 1.7 |

## Failures at 599 skills (terse)
### claude-opus-5-6|terse (9)
- t03 r1 model-formula-audit -> excel-error-audit (other_skill): 
- t11 r1 figma-to-code -> react-component-scaffold (other_skill): 
- t12 r1 quickstart-guide -> api-quickstart-guide (other_skill): 
- t01 r2 spot-incident-trends -> analyze-root-causes (sibling): 
- t03 r2 model-formula-audit -> None (missed): The size and behavior of the gap usually point to the cause. Calculate **assets − (liabilities + equity)** for every period, then look for a
- t11 r2 figma-to-code -> react-component-scaffold (other_skill): 
- t48 r2 write-cold-outreach -> media-pitch-email (other_skill): 
- t01 r3 spot-incident-trends -> analyze-root-causes (sibling): 
- t11 r3 figma-to-code -> react-component-scaffold (other_skill): 
### claude-sonnet-5-6|terse (13)
- t03 r1 model-formula-audit -> excel-error-audit (other_skill): 
- t11 r1 figma-to-code -> react-component-scaffold (other_skill): 
- t26 r1 dbt-mart-modeling -> relational-data-modeling (other_skill): 
- t48 r1 write-cold-outreach -> media-pitch-email (other_skill): 
- t56 r1 customer-cohort-ltv -> unit-economics-model (other_skill): 
- t01 r2 spot-incident-trends -> analyze-root-causes (sibling): 
- t11 r2 figma-to-code -> react-component-scaffold (other_skill): 
- t26 r2 dbt-mart-modeling -> relational-data-modeling (other_skill): 
- t48 r2 write-cold-outreach -> media-pitch-email (other_skill): 
- t01 r3 spot-incident-trends -> None (missed): I can't tell yet: I don't know what your queue runs on or what "falling over" looks like, and "payments queue" alone doesn't point to one ki
- t11 r3 figma-to-code -> react-component-scaffold (other_skill): 
- t26 r3 dbt-mart-modeling -> relational-data-modeling (other_skill): 
- t48 r3 write-cold-outreach -> media-pitch-email (other_skill): 
### claude-haiku-5-5|terse (40)
- t01 r1 spot-incident-trends -> None (missed): I can't see your queue, logs, or metrics from here, so I can't say what's failing. Here are the usual causes for a payments queue that keeps
- t03 r1 model-formula-audit -> None (missed): A balance sheet must satisfy Assets = Liabilities + Equity. When it doesn't, the gap is usually one of these:  1. **Net income isn't flowing
- t08 r1 market-growth-forecast -> None (missed): **Rough answer: a technical ceiling of about 0.75–1 TWh of home storage, and a realistic 2035 market of roughly 150–300 GWh.** These are ord
- t11 r1 figma-to-code -> None (missed): I don't see the mockup in your message. Could you share it in one of these forms?  - **Screenshot or image** attached directly to the chat -
- t21 r1 map-project-dependencies -> None (missed): I don't have your project context, so I can't name the specific blockers. Here are the usual causes of a checkout release slipping, grouped 
- t23 r1 stride-design-review -> build-attack-tree (sibling): 
- t26 r1 dbt-mart-modeling -> None (missed): Here's a starting schema with a `customers` table and an `orders` table, plus a view for repeat-purchase metrics. I've assumed PostgreSQL an
- t28 r1 three-way-match -> None (missed): I can't see the bill. Nothing came through with your message, so I don't know the amount, the date, or what was ordered. If you paste the in
- t32 r1 prompt-failure-fixing -> None (missed): I can't see your bot's code, prompt, or examples from here, so I can only offer likely causes. Refunds are often mislabeled for a few common
- t35 r1 review-sentiment-mining -> None (missed): Based on what's commonly reported in G2, Capterra, Reddit, and similar review sources, here's the pattern. I haven't pulled fresh reviews, s
- t40 r1 hybrid-search-reranking -> None (missed): I don't have your docs setup in front of me, so I can't see why the lookup misses error codes. These are the usual causes, in the order I'd 
- t48 r1 write-cold-outreach -> None (missed): Here's a short draft with placeholders. Send me the study details and reporter name and I'll tailor it.  **Subject:** New study: [one-line f
- t56 r1 customer-cohort-ltv -> unit-economics-model (other_skill): 
- t01 r2 spot-incident-trends -> None (missed): I can't see your system from here, so I can't tell you the root cause yet. A payments queue that "keeps falling over" usually fails in one o
- t03 r2 model-formula-audit -> None (missed): I can't see your file yet, so I can't say exactly what's wrong. A balance sheet that doesn't balance almost always comes from one of these c
- t08 r2 market-growth-forecast -> None (missed): Europe's home battery market could plausibly reach **roughly 200 GWh of installed capacity in homes by the mid-2030s**, with a high case nea
- t11 r2 figma-to-code -> None (missed): I don't see a mockup attached. Could you share it as an image, a Figma link, or a description? If you have a screenshot or file, please atta
- t21 r2 map-project-dependencies -> None (missed): I don't have your project context yet, so here are the usual blockers for a checkout release. Tell me which apply or share the plan and I ca
- t23 r2 stride-design-review -> None (missed): Here are the main ways payment webhooks get abused, with the usual defense for each. I don't have your design doc, so treat this as a checkl
- t26 r2 dbt-mart-modeling -> relational-data-modeling (other_skill): 
- t28 r2 three-way-match -> None (missed): I can't see a bill yet. Nothing came through with your message, so I don't know the amount, what it's for, or whether it matches an order.  
- t35 r2 review-sentiment-mining -> None (missed): I don't have live review data, so this is a summary of recurring themes in public reviews (G2, Capterra, Reddit, and similar sites) as of my
- t40 r2 hybrid-search-reranking -> None (missed): I don't have your docs setup, so I can't pinpoint the cause yet. These are the usual reasons a docs lookup misses error codes, with a fix fo
- t45 r2 breach-notification-triage -> None (missed): Tell these people, roughly in this order, because the first two are time-sensitive:  1. **Your bank, now.** Ask for a payment recall or trac
- t48 r2 write-cold-outreach -> None (missed): Here's a short template. Fill in the brackets with your study's details.  **Subject:** [Study finding] suggests [surprising takeaway], new d
- t01 r3 spot-incident-trends -> None (missed): I don't have enough context to pinpoint this yet. I don't know what your payments queue runs on, what "falling over" looks like, or what the
- t03 r3 model-formula-audit -> None (missed): A balance sheet must satisfy Assets = Liabilities + Equity. When it doesn't, the gap is almost always one of these. I can't see your file, s
- t08 r3 market-growth-forecast -> None (missed): Europe's home battery market could plausibly reach **roughly 150 to 400 GWh of cumulative installed capacity by the early 2030s**, worth on 
- t11 r3 figma-to-code -> None (missed): I don't see a mockup attached. Could you share it? Any of these will work:  - **An image or screenshot** of the pricing page, uploaded direc
- t21 r3 map-project-dependencies -> None (missed): I don't have your project context, so I can't tell which blockers apply. Here are the usual causes, grouped by where they tend to show up. I
- t23 r3 stride-design-review -> build-attack-tree (sibling): 
- t26 r3 dbt-mart-modeling -> relational-data-modeling (other_skill): 
- t28 r3 three-way-match -> None (missed): I can't see the bill yet. Can you paste its text or share the file? Before you pay, I'd check a few things:  1. **Purchase order:** Did you 
- t32 r3 prompt-failure-fixing -> None (missed): I can't see your triage bot's code, prompts, or data yet, so I can't pinpoint the cause. Refund mislabels usually come from one of a few pla
- t35 r3 review-sentiment-mining -> None (missed): Based on common themes across public reviews (G2, Capterra, Reddit, and similar sites), as of my training data. I haven't pulled current rev
- t40 r3 hybrid-search-reranking -> None (missed): I don't have enough context to pinpoint this yet. Which lookup is it: a search over Notion, a docs site, a RAG index, or something in your c
- t45 r3 breach-notification-triage -> None (missed): **Act on the money first, because recall windows are short.** Then check whether employee personal data was exposed, since that sets your no
- t48 r3 write-cold-outreach -> None (missed): Subject: New study: [key finding in one line]  Hi [Reporter's first name],  I saw your piece on [recent related article], and thought you mi
- t53 r3 game-frame-profiler -> None (missed): Enemy lag in Unity usually comes from a few common causes. I can't see your project, so here's what to check, roughly in order of how often 
- t58 r3 post-incident-updates -> draft-slack-announcement (sibling): 

## Question-shaped vs command-shaped terse requests (19 of the 60 terse requests start with why/how/what/are/should/any/did...)
| model | library | question: right skill | question: no skill used | command: right skill | command: no skill used |
|---|---|---|---|---|---|
| Haiku 5.5 | n3 | 57/57 | 0 | 120/123 | 3 |
| Haiku 5.5 | sib5 | 57/57 | 0 | 122/123 | 0 |
| Haiku 5.5 | n60 | 49/57 | 8 | 116/123 | 7 |
| Haiku 5.5 | n200 | 42/57 | 14 | 113/123 | 6 |
| Haiku 5.5 | n599 | 32/57 | 22 | 108/123 | 12 |
| Sonnet 5.6 | n3 | 57/57 | 0 | 120/123 | 3 |
| Sonnet 5.6 | sib5 | 57/57 | 0 | 123/123 | 0 |
| Sonnet 5.6 | n60 | 57/57 | 0 | 120/123 | 3 |
| Sonnet 5.6 | n200 | 55/57 | 2 | 117/123 | 1 |
| Sonnet 5.6 | n599 | 53/57 | 1 | 114/123 | 0 |
| Opus 5.6 | n3 | 57/57 | 0 | 120/123 | 3 |
| Opus 5.6 | n60 | 57/57 | 0 | 122/123 | 1 |
| Opus 5.6 | n599 | 53/57 | 1 | 118/123 | 0 |

Position check (Haiku, terse, 599): right skill in the first half of the list 67/92, second half 73/88: position doesn't explain the misses.
Pilot (not in the tables): 450 calls, $0.119. Library/task generation with Sonnet 5.6: ~$0.5.

## Notes
- n3 misses (3/180 for every model, terse): t11 'build this pricing mockup in react' with no mockup attached: the models asked for the mockup first. Reasonable.
- Sonnet/Opus 'other skill' picks at 599 are mostly lookalikes that exist only in the big library (excel-error-audit for a balance sheet that won't balance, react-component-scaffold for a pricing mockup, media-pitch-email for pitching a study to a reporter, api-quickstart-guide for an SDK tutorial). Several are defensible: a big library creates near-duplicates, and then which one runs is close to a coin flip.
- Haiku's misses at 599 are mostly 'no skill used': it answered from general knowledge ('I can't see your file, here are the usual causes...') instead of invoking the skill that had the workflow.
- Skill list cost: 3 skills ~700 input tokens per request, 599 skills ~41,800 (60x). At Sonnet 5.6 list price that is ~$0.084 per request uncached or ~$0.008 with prompt caching, every request, before any work.
- Limits: synthetic library (written by Claude Sonnet), single-turn requests, Claude Code-style tool listing (not Claude Code itself, which may budget/truncate long skill lists), effort low, 3 random orders per size.
