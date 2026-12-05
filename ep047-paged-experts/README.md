# EP047: do MoE models really keep reusing the same experts? (SGLang Paged Experts, checked on a CPU)

Video: Tokenwright EP047. Story: LMSYS "Paged Experts" (2 Dec 2026), which runs a 167 GB DeepSeek model on a 16 GB GPU by keeping
only some experts on the card and relying on "consecutive tokens keep returning to the same experts".

- `trace.py gen` greedy-generates answers for 16 prompts (prompts.json) with IBM Granite 3.1 1B-A400M (32 experts, top-8, 24 layers);
  `trace.py trace` records every router's top-8 choice for prompt + answer (traces/*.npz: prefill and decode, shape layers x tokens x 8).
- `analyse.py` replays the routing through LRU expert caches (SGLang's default), random-routing and Belady baselines, frozen hot sets,
  and 4 users decoding together. Results: DATA.md, summary.json, analyse.txt.

Model: download ibm-granite/granite-3.1-1b-a400m-instruct (rev 0da7a48b) into models/granite-1b-a400m. Needs torch (CPU) + transformers 5.x.
This is a simulation of the cache policy, not SGLang and not a GPU benchmark.
