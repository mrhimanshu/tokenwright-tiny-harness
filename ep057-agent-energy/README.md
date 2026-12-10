# ep057-agent-energy: one coding-agent task vs one chat question, counted with OpenAI's "active tokens" rule

Video: Tokenwright EP057. Results and caveats: [DATA.md](DATA.md).

OpenAI's "Inference Water and Energy Use" (9 Dec 2026) splits measured GPU energy across requests by
active tokens = uncached input + generated tokens (cache reads left out). This folder counts Claude's tokens the same way:
12 chat questions vs Claude Code (headless) and a 69-line harness on 5 small tasks and one real more-itertools bug.
Tokens, not watt hours: Anthropic publishes no energy per token.

    python energy_lab.py chat 0 3                 # needs ~/.config/anthropic/key
    python energy_lab.py claude_code 0 3          # needs Claude Code at /opt/claude-npm/bin/claude (edit CLAUDE)
    python energy_lab.py session 0 3
    python energy_lab.py tiny_cache 0 3 ; python energy_lab.py tiny_nocache 0 3
    python analyse.py

tasks/t6_real is more-itertools (MIT licence, github.com/more-itertools/more-itertools, commit bb951d4) with one injected bug.
