# EP048: IBM Granite Docling V2 vs NVIDIA Nemotron 3.5 Parse on the same 27 pages (Tokenwright, 6 Dec 2026)

IBM's model card puts Granite Docling V2 500M (94.0) above Nemotron 3.5 Parse (91.6). In EP034 I built 27 pages with known answers
(reports, invoices, unlabelled bar charts, real IAM handwriting, Hindi) and ran Nemotron on a 4-core CPU with no GPU. Here IBM's model gets
the same pages, the same scorer and the same machine.

- Pages and answers: `../ep034-nemotron-parse/pages/` and `truth.json` (copied here). EP034 raw outputs: `../ep034-nemotron-parse/results/`.
- `run_docling.py <d500m|d2b> out.jsonl pages...`: model-card Transformers code on CPU (bf16, THREADS=3, prompt `<doclang>`, density router for
  the 500M; `ROUTE=none` for the 2B, which has no router). Saves the DocLang and the docling-core Markdown. Models from
  huggingface.co/ibm-granite/granite-docling-v2-500m and -2b into `models/d500m`, `models/d2b` (sha256 in DATA.md).
- `score.py`: EP034's scorer, unchanged except that it reads the Markdown for Docling and also scores EP034's results (put them in `ep034/results/`).
- `speed_pair.sh`: paired, order-shuffled speed test vs Nemotron 3.5 Parse (needs EP034's `run_nemotron.py` env: transformers 5.6.1, timm, open_clip).
- Write-up with every number: `DATA.md`.

Headline: text/tables tie (2 vs 1 wrong cells of 288, one was $1,799.28 → $1,709.28), clean Hindi 1.9% vs 18.6% wrong letters, but one Hindi page
came out in Gujarati script; charts 0/38 values (Nemotron 38/38 within 2); handwriting 4.9% vs 2.4% (2B: 2.0%); ~2.7x faster per page and 1.8 vs 4.7 GB.
