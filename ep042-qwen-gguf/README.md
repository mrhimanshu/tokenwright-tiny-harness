# EP042: the free 1 GB Qwen2.5-1.5B GGUF vs Claude Haiku 5.5 (Q2_K vs Q4_K_M vs Q8_0)

Tokenwright episode 42 (30 Nov 2026). The claim (AlphaSignal, 30 Nov 2026): the official Qwen2.5-1.5B-Instruct GGUF "handles classification,
document summarization, and structured data extraction well", Q2_K 753 MB / Q4_K_M 1.12 GB / Q8_0 1.89 GB.
I ran all three files on a 4-vCPU box (no GPU) on the same 300 items and prompt that Claude Haiku 5.5 got in EP041
(SST-2, banking77, ANLI R3 × 100, 3 runs) plus a 50-message JSON extraction test. Results: DATA.md.

```
# models (sha256 checked against the HF API) go in models/
pip install llama-cpp-python==0.3.38 anthropic
python run.py --n 100 --reps 3                                   # 2,700 classification answers (needs ../ep041-thinking-off data files, copied in data/)
python extract.py --arms q2_k,q4_k_m,q8_0 --out extract_results.jsonl
python extract.py --arms haiku --out extract_haiku.jsonl          # needs a key in ~/.config/anthropic/key
python analyse.py                                                # reads ../../EP041-thinking-off/lab/summary.json for the Haiku rows
```
Headline: sentiment Q4_K_M 92.3% vs Haiku 95.0%; banking77 44.7% vs 87.0%; ANLI 35.0% (chance level) vs 56.0%; Q2_K made up 26.8% of its labels;
JSON extraction all-5-fields Haiku 100%, Q8_0 98.0%, Q4_K_M 91.3%, Q2_K 43.3%.
