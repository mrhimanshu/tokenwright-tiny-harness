# EP079 FACTS: "AI wrote a chip kernel to 97% of roofline in 28 hours", the loop tested on one CPU core with Claude

## Story
- AlphaSignal daily, Mon 21 Dec 2026 15:49 UTC, Signals #1 (6,751 likes): "OpenAI models optimize a custom AI chip kernel to 97% peak performance in 28 hours".
- Primary: OpenAI, "From better models to faster inference with Etched", 18 Dec 2026, https://openai.com/index/faster-inference-with-etched/
  - Models got "documentation for Etched's programming model and architecture", wrote a Kimi K3 Gated MLA kernel and "optimized it to 97% of roofline in 28 hours"; roofline = "performance ceiling for a workload given the hardware's compute and memory-bandwidth limits". Output cosine similarity above 0.999 vs reference.
  - They used "measured feedback to discover which changes work".
  - Other numbers: Kimi K3 2.8T prefill throughput per chip +14.21% in 30 h (from an engineer-tuned baseline); DeepSeek-V3.1 671B decode +27% (concurrency 1), +49% (16), +116% (256); Kimi KDA decode +21.25% at concurrency 8.
  - Not stated: which models, how many attempts/compute-hours, the roofline calculation. Self-reported, no third-party check, no kernels released, "first-gen system".
- Coverage (19-21 Dec): The Decoder, Dealroom, Crypto Briefing etc. YouTube 14-21 Dec: 5+ explainer videos (Build With Daksh, YAM Studio, Inboxsmith, RuntimeWire, AI Tech in 10 Seconds), none run the loop themselves.

## Our test (lab/, 21 Dec 2026)
- Same loop, scaled to what this box has: docs (lab/docs.md: task, rules, machine facts, measured peak) -> Claude writes sgemm.c -> gcc 12.2 -O3 -march=native -> full correctness check (n = 64, 192, 448, + 4,000 entries at 1024; rel err < 1e-4) -> timed (best of 6 calls at n = 1024, two alternating input sets, both outputs re-checked so caching can't cheat) -> result sent back. 6 rounds per run.
- Kernel: float32 matrix multiply (sgemm), single core, no threads, no BLAS. Compute-bound, so the roofline = the core's FMA peak.
- Machine: AMD EPYC 9354P (Zen 4), AVX-512, one core of a shared 4-core cloud VM.
- Measured ceilings (21 Dec 22:02 UTC): FMA peak 270-271 GFLOPS (lab/peak.c, 16 AVX-512 chains); OpenBLAS 0.3.31 single thread (numpy) 207 GFLOPS at n=1024 (76%), 223 at 2048 (82%).
- Baselines: textbook triple loop 0.5-0.55 GFLOPS (0.2% of peak); loop-reordered (i-k-j) 45-47 GFLOPS (17%).
- Models: claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5; 3 seeds each.
- Big caveat: matrix multiply on x86 is one of the most written-about kernels there is (BLIS, GotoBLAS papers, endless tutorials). Etched's chip was NOT in OpenAI's training data; this CPU's tricks are. So we test the loop, not the "unseen hardware" part.
