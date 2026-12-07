# EP051 lab: screenshot vs Figma-style design data (7 Dec 2026, 22:00–22:15 UTC)

## Setup
- 3 reference UIs I built with a fictional codebase's design system (`designs/tokens.css`: 12 colours, spacing, radius, type tokens;
  deliberately odd values like brand #5B4BDB, radius 18px, text 15px/19px so defaults can't match by luck):
  `pricing` (440x535), `signin` (420x655), `usage` (680x350). Inter fonts (Regular, SemiBold, Bold).
- `extract.cjs` (Playwright/Chromium) builds the four inputs from each reference:
  - **screenshot**: 1x PNG of the frame (what you paste into an agent without the MCP; also Figma's `get_screenshot`).
  - **messy**: Figma-style `get_design_context` JSX for a file with no auto layout, no variables, default layer names
    ("Frame 4", "Group 3", text layers named by content): absolute left/top/w/h, raw hex, `get_variable_defs` = {}.
  - **clean**: the same format for a well-built file: flex (auto layout), semantic names (PricingCard, PriceRow…),
    `var(--token,fallback)` values, plus the `get_variable_defs` list.
  - **clean_shot**: clean + the screenshot (Figma's recommended flow calls get_design_context + get_screenshot).
  - We did NOT call Figma's server (no Dev/Full seat; Starter = 6 calls a month). The JSX format follows Figma's docs (React + Tailwind, data-name).
- Same prompt for every arm (`run.py`): implement as one HTML file, frame W px wide = whole page, link and use tokens.css
  (contents included in every prompt), maintainable + responsive.
- Models: Claude Sonnet 5.5 (n = 5 per design per arm = 15 per arm) and Claude Opus 5.5 (n = 3 per design = 9 per arm), default settings
  (adaptive thinking). 96 scored builds. 102 API calls (6 Sonnet signin builds redone after an extractor bug dropped "New to Acme?" from
  the design-data inputs; old outputs kept in discarded_buggy_input/). API spend ≈ $4.6 (logged usage).
- Scoring (`score.cjs`, `probe.cjs`, `analyse.py`, `final2.py`): render each build in Chromium at the frame width.
  - pixel_off = % of pixels differing by > 24/255 in any channel from the reference screenshot (canvas padded to the taller one).
  - value probes: for every visible text (11–12 per design) its font-size, colour, line-height (+ weight, except 500 vs 400,
    which renders the same with our fonts) vs the reference; card box = radius/padding/border/background of the main card.
  - hardcoded colours = hex/rgb literals outside var() fallbacks; absolute-positioned elements; overflow/overlap at 360 px.

## Results (pooled Sonnet 5.5 + Opus 5.5, 24 builds per arm)
| input | pixel-exact builds | median pixels off | all text values right | card box right | hardcoded colours |
|---|---|---|---|---|---|
| screenshot only | **0 / 24** | **6.3%** | 4 / 24 (93.6% of values) | 19 / 24 | 0 |
| messy design data | 8 / 24 | 1.0% | 21 / 24 (99.7%) | 24 / 24 | 0 |
| clean design data | **18 / 24** | **0.0%** | 24 / 24 (100%) | 24 / 24 | 0 |
| clean + screenshot | 13 / 24 | 0.0% | 24 / 24 (100%) | 24 / 24 | 0 |

Per model: Sonnet screenshot 0/15 exact (median 6.8% off), clean 9/15 (all 6 misses = pricing, its own @media breakpoint
firing at the 440 px design width); Opus screenshot 0/9 (6.0%), clean 9/9 exact, clean+shot 5/9, messy 4/9.

## What went wrong with screenshots (24 builds)
- Wrong token, not a hardcoded colour: the "Most popular" badge used `--color-brand-strong` (#4636C2) instead of `--color-brand` in 5 of 8 pricing builds.
- The 1 px card border (#E2E4EC on white) was dropped in 3 of 8 pricing builds.
- Button padding 16 px instead of 12 (taller button) in 5 of 8 pricing builds; line-heights guessed (normal/18px vs 1.45).
- Usage: "Monthly quota" weight/line-height, badge padding.

## Messy files
- Claude rebuilt the absolute-positioned layers as flex layouts: absolute elements in 1 of 24 messy builds (the clean arms had 5, all visually hidden checkboxes).
- Raw hex in the messy JSX was mapped back to our tokens: 0 hardcoded colours.
- Cost of mess: 8/24 pixel-exact vs 18/24 clean; most misses = button/badge heights from fixed h-[46px] vs padding (1–2 px).
- Responsive check at 360 px: no horizontal overflow or text overlap in any of the 96 builds (frames are small, single cards).

## Surprises
- 0 hardcoded colours in all 96 builds, even from a screenshot: with the codebase's tokens.css in the prompt, the agent uses tokens anyway. The win from design data is the *right* token.
- Adding the screenshot to clean data did not help: 13/24 exact vs 18/24 (1 px shifts in signin, Opus).
- Sonnet's own mobile breakpoint (max-width 480 px) fired at the 440 px design width in most pricing builds (all arms).

## Caveats
- Small single-card frames I designed; real Figma files are bigger (Figma's docs: large nodes get cut off).
- Not Figma's live server: inputs rebuilt in its documented format by my script.
- Pixel metric is strict (a 1 px shift counts); value probes compare computed CSS, so equivalent layouts with other structure can count as misses (e.g. placeholder colour, transparent vs white on white).
- Fonts: no Inter Medium face, so 500 renders as 400 and isn't counted.
