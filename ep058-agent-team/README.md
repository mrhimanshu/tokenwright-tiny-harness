# EP058: does a team of 16 AI agents beat one? (toy-car drag puzzle)

Tokenwright episode 58 (11 Dec 2026). Inspired by OpenAI + Mazda's 16-agent CX-5 drag study (9 Dec 2026).
`car.py` is a toy analytic "car" (8 knobs, 4 regions, nose-wake coupling, flow separation): NOT CFD.
`agent.py` runs the arms (solo, specialists, crowd16, team16, team16x, team16r6, surrogate) on the Anthropic API with the same 48-simulation budget.
`analyse.py` -> `summary.json`; results in `results.jsonl`, every board/trajectory in `traces/`. Findings: `DATA.md`.

    pip install anthropic numpy
    python agent.py solo haiku 0 6
    python agent.py team16 haiku 0 6
    python analyse.py
