# EP088: GPT-Ada's 7,488-point scarf, written by Claude

OpenAI's GPT-Ada (Voyager preview, Dec 2026) animated a scarf made of 7,488 simulated points. GPT-Ada drives professional simulators; here we asked three Claude models to write the cloth solver itself, from one chat-style request, and checked the physics with hidden tests.

- `tasks.py`: the 4 requests (scarf, pendulum, orbit, bouncing ball) and the exact `simulate()` interfaces
- `check.py`: hidden physics checks with known answers (stretch, pinned edge, hang length, wind, stability; exact pendulum period, orbit invariants, bounce heights)
- `ref/`: our reference solutions used to validate the checks (+ a forward-Euler pendulum that fails)
- `run.py`: one API call per run, arms `plain` and `verify` (one extra sentence)
- `results.jsonl`, `summary.txt`, `DATA.md`: results; `files/`: every generated program and reply
- `viz/`: scripts that dumped and drew the scarves

Video: Tokenwright on YouTube. Results in DATA.md.
