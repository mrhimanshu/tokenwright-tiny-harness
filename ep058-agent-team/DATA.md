# EP058 DATA (11 Dec 2026, 06:05–06:45 UTC; Anthropic API; total $6.05)

Puzzle: lab/car.py (toy car, 8 knobs, 350 counts baseline; best known 316.45 = -9.6% from 300 random-restart hill climbs).
Budget for every arm: 48 full-car simulations (specialists: 4 x 12 local sims + 1 combined; surrogate arm: 4 real sims + up to 100 surrogate calls).
Score = best drag of any simulated design in the run. n = 6 (Haiku main arms), 5 (Haiku variants), 3 (Sonnet).

| Arm | Model | n | median best | % vs 350 | range | median wall | $/run | notes |
|---|---|---|---|---|---|---|---|---|
| Solo: 1 agent, 48 sims | Haiku 5.5 | 6 | 318.5 | -9.0% | 318.2–319.5 | 55 s | 0.020 | used 26–43 sims, stopped itself |
| Solo | Sonnet 5.5 | 3 | 318.1 | -9.1% | 317.7–318.4 | 117 s | 0.43 | used 39–46 sims |
| Specialists: 4 region agents, local metric only | Haiku | 6 | 343.8 | -1.8% | all identical | 19 s | 0.010 | each hit its local optimum exactly |
| Crowd: 16 agents x 3 sims, no sharing | Haiku | 6 | 338.6 | -3.3% | 324.5–343.2 | 13 s | 0.030 | |
| Team: 16 agents (4 teams of lead + 3), 3 rounds, shared board | Haiku | 6 | 333.2 | -4.8% | 328.9–340.7 | 9 s | 0.033 | unique designs in round 3: 3,7,4,8,3,4 of 16; run 0: 14 of 16 re-submitted the prior board best; round-1 best = same design (343.35) in all 6 runs |
| Team + "don't copy" rules | Haiku | 5 | 340.5 | -2.7% | 335.1–342.2 | 8 s | 0.033 | round 3 unique 6–10 of 16; not better |
| Team, 6 rounds (96 sims) | Haiku | 5 | 334.0 | -4.6% | 330.8–341.0 | 17 s | 0.12 | last-round unique 1–5 of 16 |
| Team | Sonnet 5.5 | 3 | 320.6 | -8.4% | 319.7–321.3 | 55 s | 1.11 | round 3 unique 14,16,13 of 16 (no herding) |
| Surrogate: 100 free predictions + 4 real sims | Haiku | 6 | 322.8 | -7.8% | 318.3–326.9 | 44 s | 0.015 | used 1–3 real sims |

## Key facts for the script
- Nose trap: the nose specialist's pick (slope 0.8, radius 0.5) cut the nose's local pressure loss 20.3% (87.5 -> 69.7) but on the full car drag went UP 5.8% (350 -> 370.3). All four specialists combined: 343.8 (-1.8%), vs -9.0% for one agent seeing the whole car.
- Same 48-sim budget: one Haiku agent -9.0% (all 6 runs within 318–320); 16 Haiku agents with a shared board -4.8%. 16 independent agents -3.3%. Sharing helped a bit; it did not beat one agent.
- Herding: Haiku team, round 1 best = 343.35 in all 6 runs (most agents tried the same small nose change); in round 3, 3–8 of 16 designs were unique: the rest re-submitted the board's best design. Telling them "don't copy" (team16x) made it no better (-2.7%); 6 rounds (96 sims) no better (-4.6%).
- Smarter model fixes the herding: Sonnet 5.5 team 13–16 unique designs in round 3, -8.4%, close to one Sonnet agent (-9.1%), at 2.6x the cost ($1.11 vs $0.43 per run).
- Where the team wins: the clock. Team = 3 rounds of parallel sims; one agent = 26–46 sims one after another. If one real CFD run takes a day, that is 3 days vs ~5–6 weeks. Wall time here: Haiku team 9 s vs solo 55 s (sims are instant in the toy).
- Solo agents first got under 320 on sim 22–40 (Haiku) and 27–37 (Sonnet): the last few percent come late, which needs many sequential steps.
- Surrogate: least-squares quadratic fit on 150 simulated "ordinary" designs (knobs within +-0.6); mean error 0.09% on ordinary designs, 2.3% over the full range. Agents probed extreme designs where it was over-optimistic by up to 49 counts (predicted ~300, real ~350), but every agent checked its pick with a real sim; final picks' prediction error 0.1–0.4 counts. Result -7.8% with 1–3 real sims (plus the 150 sims it took to build the surrogate).
- Cost: lab total $6.05 (guideline ~$5): Sonnet team 3 runs $3.34 + one crashed Sonnet team attempt (forced tool_choice unsupported).

## Caveats
- Toy analytic puzzle, not CFD and not a car; built to have the Mazda structure (local metric vs whole car, nose-wake coupling). Results say how agents organise a search, not how they do aerodynamics.
- OpenAI's teams ran on an unreleased internal model with real tools and days per run; we used Haiku/Sonnet 5.5 with instant sims.
- Team agents get one design per round (no follow-up within a round); the solo agent gets feedback after every sim. That is the trade being tested.
- No temperature control on the 5.5 API: variance is measured with n runs.
