# EP097 DATA (30 Dec 2026, 22:40-23:45 UTC)

Claude builds 7 everyday phone apps from a one- or two-sentence description (single HTML file, test ids given), a robot taps through hidden checks
(Playwright 1.65, headless Chromium 1254, 390x844 phone screen, fake clock, Europe/London). Then the Codex loop: one bug report if anything failed,
then two change requests in the same conversation (A = an app-specific feature, B = "add a dark mode toggle and remember my choice"),
every check re-run after each step. API defaults, n = 3 per model per app = 63 conversations, 194 Claude replies, 1,213 check runs (final checker).

## First build (round 0), final checker
| model | apps that passed every check | happy-path checks | edge checks | $ per app | median lines | median output tokens | median seconds |
|---|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | 20/21 | 45/45 | 65/66 | 0.0023 | 266 | 3,926 | 14.4 |
| Claude Sonnet 5.6 | 21/21 | 45/45 | 66/66 | 0.0255 | 137 | 2,239 | 12.5 |
| Claude Opus 5.6 | 21/21 | 45/45 | 66/66 | 0.0625 | 169 | 2,748 | 18.8 |

Edge checks: tip with 0 people / cents / changing people after a result; list blank items / reopen with ticks kept; stopwatch resume / double-tap start / laps + reset / 75 s;
converter decimals / clearing / switching boxes; water below zero / reopen / 10 glasses / the next morning; splitter same payer twice / 100 + 0.01 + 0.01 / bad amounts;
timer zero + Done / double-tap start / reset stays.

## Change requests (same conversation, all checks re-run)
| model | change A works | dark mode works (after reopening) | earlier checks broken by a change |
|---|---|---|---|
| Haiku 5.5 | 21/21 | 20/21 | 0 |
| Sonnet 5.6 | 21/21 | 21/21 | 0 |
| Opus 5.6 | 21/21 | 21/21 | 0 |

## Every real Claude bug (2 of 194 graded app versions: 63 first builds, 5 fixes, 126 changed versions)
- h55_split_r1 (first build): 100 + 0.01 + 0.01 split three ways gave Ann +66.64, Ben -33.32, Cat -33.32 (sums to 0, but the fair answer is +66.66 / -33.33 / -33.33).
  Each payment was split separately and the leftover cent always went to the first person on the list, so Ann paid 2 cents too much. One plain bug report fixed it (4/4).
- h55_convert_r1 (after "add dark mode"): a CSS rule (`html:not([data-theme="light"])` outside the media query) made the page open dark while the code thought it was light,
  so the first tap on the toggle changed only the icon (background luminance 0.08 before and after).

## The robot's mistakes (flagged at run time, each was my checker's fault; fixed and re-scored)
1. Pilot: Sonnet's water tracker disabled the minus button at 0; the robot timed out trying to tap it and called it a failure. (A disabled button is correct.)
2. My own reference stopwatch "failed" resume/double-start: the fake clock kept running in real time between taps under load (fixed with clock.pauseAt).
3. Sonnet tip calculator x3: 10 + 15% / 3 = 3.84 each, rounded UP on purpose with a note ("Rounding up adds $0.02") so the bill is covered. Robot wanted 3.83.
4. Haiku focus timer x1: at zero the display itself changed to "Done" instead of 00:00. Robot wanted digits.
5. Stopwatch lap times x2 (Haiku, Opus): newest lap listed first. Robot assumed oldest first.
6. Splitter remove x2 (Haiku, Opus): newest payment listed first; the robot removed the wrong row.
7. Dark mode (pilot): robot read the colour mid-fade (CSS transition) and missed backgrounds set on <body> when <html> is transparent.
Fix round: 5 bug reports were sent; 4 were the robot's false alarms (Claude "fixed" a correct app anyway, e.g. Sonnet switched to 3.83), 1 real (fixed).

## Cost
Total API spend $7.58 at list prices (Haiku $0.1/$0.5, Sonnet $2/$10, Opus $4/$20 per M tokens): builds $1.90, fixes ~$0.11, change requests $5.59 (Opus $3.95: each change resends the whole conversation).

## Caveats
Small apps (137-266 lines), web not SwiftUI (Codex's preview runs a SwiftUI subset; we couldn't test Codex itself), the prompt gave the test ids (real users don't),
the checks are mine (7 robot mistakes found so far; there may be more), n = 3 per cell, API defaults.
