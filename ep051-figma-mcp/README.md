# EP051: Figma MCP design data vs a screenshot, 96 builds

The same UI task given to Claude Sonnet 5.5 and Claude Opus 5.5 with four kinds of input: a screenshot, "messy" Figma-style
design data (absolute positions, raw hex, default layer names), "clean" design data (auto layout, semantic names, variables),
and clean data + screenshot. Each build is rendered in Chromium at the design width and compared with the original, pixel by pixel and value by value.
We did not call Figma's live server (no Dev/Full seat): `extract.cjs` rebuilds its `get_design_context` / `get_variable_defs` outputs in the documented format.

Results and caveats: [DATA.md](DATA.md). Inputs: `inputs/<design>/`. Every build: `outputs/<model>/<design>/<arm>_<rep>.html`.
Run: `node extract.cjs pricing signin usage` → `python run.py claude-sonnet-5-5 5` → `node score.cjs` → `node probe.cjs` → `python analyse.py && python final.py && python final2.py`.
Video: Tokenwright on YouTube (episode 51).
