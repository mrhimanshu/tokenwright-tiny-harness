# EP097: "Describe an app, tap a working prototype": tested on Claude with a robot that taps

Video: Tokenwright EP097 (YouTube @Tokenwright). Story: OpenAI's Codex Cloud live iPhone app previews (28 Dec 2026), tested on Claude with web apps.

- `apps.mjs`: the 7 app descriptions, the test ids, every hidden check (happy + edge) and the two change requests.
- `check.mjs`: the robot (Playwright, headless Chromium, 390x844, fake clock). `node check.mjs <app> <dir> [A|AB]`.
- `run.py`: first build + one bug-report round. `change.py`: two change requests in the same conversation.
- `analyze.py`: re-runs the final checker on every saved app and writes `summary.json`. `DATA.md`: results, every real bug, every robot mistake.
- `runs/<model>_<app>_r<rep>/r0..r3/`: Claude's reply, the app it wrote, and the robot's checks. `ref/`: my reference apps used to validate the robot.

Results (30 Dec 2026): happy-path checks 135/135, edge checks Haiku 65/66, Sonnet 66/66, Opus 66/66; 126 change requests broke 0 earlier checks; 2 real bugs (both Haiku), 7 robot mistakes. See DATA.md. Total API spend $7.58.
