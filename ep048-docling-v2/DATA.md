# EP048 DATA: IBM Granite Docling V2 on EP034's 27 pages (lab runs 6 Dec 2026, 06:10–09:00 UTC)

Raw: results/d500m.jsonl (every DocLang output + Markdown), results/chart_detailed_d500m.jsonl, results/speed_*.jsonl, results/d2b.jsonl ·
scores: scores.jsonl · summary: summary.json · EP034 baselines: ep034/ (same pages, same scorer) · answers: truth.json · per-run log: run_all.log
Machine: 4-core AMD EPYC server, container capped at 3.6 CPUs, no GPU; torch 2.15.0+cpu, transformers 5.26.0, docling-core (DocLang → Markdown).
Granite Docling V2 500M (rev 5c75509, sha256 eb2407…8338 ✓) and 2B (rev 1188de9, sha256 c2b92b…86a3 ✓), bf16, 3 threads, greedy,
model-card code (prompt "<doclang>", density router on for the 500M; the 2B has no router, card code without it). API spend $0.
EP034 numbers (Nemotron 3.5 Parse, Parse 2.0, Claude) were measured on the same box on 26–27 Nov 2026 and are re-scored here with the same score.py.

## Accuracy (27 scored pages; the 500M also read 4 Hindi control pages)
| kind | IBM Docling V2 500M | NVIDIA Nemotron 3.5 Parse (EP034) | Parse 2.0 (EP034) | Claude Haiku 5.5 (EP034) |
|---|---|---|---|---|
| reports, wrong letters (6 pages) | 0.06% (one tiny slip on hardreport3) | 0% | 24.0% on hard 2-column (reading order) | 0% |
| tables, wrong cells (288) | **2 / 288** | 1 / 288 | 0 / 288 | 0 / 864 |
| charts, values read (38 bars) | **0 / 38** (outputs `<picture>` + "Bar chart") | 38 / 38 within 2, 30 exact | 27 / 38 within 2 | 114 / 114 exact |
| handwriting, wrong letters (3) | 4.93% (1.5 / 8.1 / 5.2) | 2.39% | 9.08% | 0.39% |
| Hindi clean (3) | **1.87%** (0.9 / 3.0 / 1.7) | **18.55%** (26.0 / 18.9 / 10.8, legacy-font mojibake) | 1.13% | 0% |
| Hindi small photographed (3) | 4.35% (3.1 / 7.3 / 2.7) | 0.79% | 1.57% | 0% |
| Hindi controls | ctrlsmall1 0.3, ctrlphoto1 2.5, ctrlphoto2 2.2, **ctrlsmall2 98.7% (wrote the Hindi in Gujarati script)** | 26.0 / 25.1 / 2.6 / 16.3 | – | – |

- Table misses: hardtable2 "Noise-cancelling headset" line total **$1,799.28 → $1,709.28** (a wrong digit, no warning);
  hardtable3 item name "Noise-cancelling" → "Noise-canceling" (spelling "corrected" to US English; every number in that row right). All 6 table totals right.
- Hindi errors on 9 of 10 pages are small marks: dropped nukta (मक़बरा → मकबरा), conjuncts (बांग्लादेश → बांलादेश), vowel signs (सातवाँ → सातवों); range 0.3–7.3%.
- **ctrlsmall2 (Taj Mahal paragraph, small clean print): the 500M wrote every Hindi word in Gujarati letters** ("ताजमहल भारत के उत्तर प्रदेश" → "તાજમહલ ભારત કે ઉત્તર પ્રદેશ"):
  same words, wrong alphabet, CER 98.7%. Greedy decoding, so it is deterministic for these settings. ctrlsmall1 (same size, other paragraph) was fine (0.3%).
- Pages broken (CER > 10%): Nemotron 3.5 6 of 10 (font-code text), Docling 500M 1 of 10 (wrong script). Mean over the same 10 pages: Nemotron 12.8%, Docling 12.2% (the one page dominates).
- Handwriting example (hand2): "Laud was enthusiastically hated" → "Land van enthusiasm hitted"; hand1 "Boaz" → "Beaz", "take" → "tate".
- Charts: the default prompt keeps the title, the source line and the caption text, then `<picture><label value="bar_chart"/>` with no values.
  Second chance, prompt `<doclang> [<detailed>]` (chart1, chart2, hardchart1): a description is added ("A bar chart displays the average response
  time in milliseconds for London, Paris, Frankfurt, Mumbai, Tokyo, and Sydney.") but still no bar values (0 of 20 bars).
- Density router: sent 0 of 31 pages to the fine (256 tokens/tile) route; every page used 475 input tokens.

## Speed (paired, shuffled: same page, both models back to back, random order per page, 3 threads each, load time excluded)
Another job (a Chokepoint render) was using the CPU the whole time (1-min load 4–12), so single times swing a lot; only the pairs are comparable.
| page | Docling 500M s | Nemotron 3.5 s | ratio | load (doc/nemo) | peak RSS GB (doc/nemo) |
|---|---|---|---|---|---|
| report2 | 374.3 | 333.5 | 1.12 | 10.59/11.93 | 1.75/4.62 |
| table2 | 36.9 | 166.2 | 0.22 | 4.83/5.78 | 1.79/4.64 |
| hand2 | 62.0 | 206.1 | 0.30 | 6.74/8.91 | 1.82/4.61 |
| hindi2 | 85.3 | 258.8 | 0.33 | 7.10/8.83 | 1.78/4.69 |
| hardreport2 | 173.0 | 190.0 | 0.91 | 10.27/7.48 | 1.83/4.7 |
| hardtable2 | 36.1 | 134.1 | 0.27 | 4.01/4.55 | 1.82/4.62 |
- Docling faster on 5 of 6 pages; median 73.6 s vs 198.1 s (2.7x), median per-pair ratio 0.32. Sum 768 s vs 1,289 s.
- Quiet-moment single runs of the 500M: 25 s (report1 smoke test, load ~2), 31–35 s for the photographed reports.
- Peak memory 1.8 GB (Docling 500M) vs 4.7 GB (Nemotron 3.5). IBM's H100 figure (18.5 pages/s with vLLM + MTP) is not reproducible on a CPU.

## The 2B (spot check)
Granite Docling V2 2B on 4 pages (the 3 handwriting pages + hardtable2), card code (no density router: 1,819 input tokens per page vs 475 for the 500M).
| page | 2B wrong letters / cells | 500M | Nemotron 3.5 |
|---|---|---|---|
| hand1 | 2.30% | 1.53% | 2.30% |
| hand2 | 2.98% ("Land was enthusiastically hated") | 8.09% | 3.40% |
| hand3 | 0.74% | 5.19% | 1.48% |
| handwriting mean | **2.01%** | 4.93% | 2.39% |
| hardtable2 | 56/56 cells, $1,799.28 right | 55/56 ($1,709.28) | 56/56 |
Times 59–109 s per page at a quieter moment (load ~4); not paired, so no speed claim. Spot check only: 4 pages.

## Caveats
27 synthetic pages built for EP034 (plus real IAM handwriting lines), one CPU box shared with another job, default model-card settings, greedy decoding.
This is a sanity check of IBM's claim on independent pages, not a benchmark. IBM's own scores use ground truth IBM converted to DocLang; two of its ten sets are private.
