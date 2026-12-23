# EP083: AI data extraction from trial reports, rebuilt layer by layer

Tests the claim in arXiv 2612.27714 (SR Data Extraction Plugin: Claude Haiku 5.5 found 36.3% of arm-level numbers on 138 real studies)
on 12 synthetic trial reports with known numbers, made messier one layer at a time. See DATA.md for results and caveats.

    python cases.py                       # writes cases/tNN/report*.txt + truth.json
    NAMES=review HINT=compute python run.py claude-haiku-5-5 t03 long all
    python summarize.py                   # summary.txt / summary.json

Formats: clean, pdf, derived, long. NAMES=report|review. HINT=none|compute|nosys. Batch: all|pairs.
Video: Tokenwright on YouTube.
