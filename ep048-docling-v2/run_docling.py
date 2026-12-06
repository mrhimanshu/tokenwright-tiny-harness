#!/usr/bin/env python3
"""Run Granite Docling V2 (500M or 2B) on CPU over page images, model-card settings.

usage: run_docling.py <d500m|d2b> <out.jsonl> page1.png [page2.png ...]
env: THREADS (default 1), DTYPE (bfloat16), ROUTE (auto|coarse|fine), PROMPT (default "<doclang>")
Writes one JSON line per page: model, page, seconds, route_s, fine, new_tokens, rss, raw (DocLang) and markdown.
Skips pages already in out.jsonl (resume).
"""
import json, os, sys, time, resource
from pathlib import Path

import psutil
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText, AutoProcessor

name, out = sys.argv[1], Path(sys.argv[2])
pages = sys.argv[3:]
mdir = Path(__file__).resolve().parent / "models" / name
torch.set_num_threads(int(os.environ.get("THREADS", "1")))
DT = getattr(torch, os.environ.get("DTYPE", "bfloat16"))
ROUTE = os.environ.get("ROUTE", "auto")
PROMPT = os.environ.get("PROMPT", "<doclang>")
MAX_NEW = int(os.environ.get("MAX_NEW", "6000"))

done = set()
if out.exists():
    for line in out.read_text().splitlines():
        done.add(json.loads(line)["page"])

proc = psutil.Process()
t0 = time.time()
processor = AutoProcessor.from_pretrained(mdir)
model = AutoModelForImageTextToText.from_pretrained(mdir, dtype=DT).eval()
load_s = time.time() - t0
nparams = sum(p.numel() for p in model.parameters())
print(f"[{name}] loaded in {load_s:.1f}s, params {nparams/1e9:.3f}B, rss {proc.memory_info().rss/1e9:.2f} GB, threads {torch.get_num_threads()}", flush=True)

try:
    from docling_core.transforms.deserializer.doclang import DocLangDocDeserializer
    deser = DocLangDocDeserializer()
except Exception as e:  # keep running; markdown can be rebuilt later
    print("no docling-core deserializer:", e, flush=True)
    deser = None


def cpu_steal():
    with open("/proc/stat") as f:
        v = [int(x) for x in f.readline().split()[1:]]
    return v[7], sum(v)


for p in pages:
    pid = Path(p).stem
    if pid in done:
        continue
    image = Image.open(p).convert("RGB")
    messages = [{"role": "user", "content": [{"type": "image", "image": image}, {"type": "text", "text": PROMPT}]}]

    def prepare(fine):
        kw = {} if ROUTE == "none" else {"processor_kwargs": {"fine_route": fine}}  # 2B has no density router (card code)
        return processor.apply_chat_template(messages, add_generation_prompt=True, tokenize=True, return_dict=True,
                                             return_tensors="pt", **kw).to(dtype=DT)

    s0, tot0 = cpu_steal()
    t = time.time()
    with torch.inference_mode():
        inputs = prepare(False)
        route_s = 0.0
        if ROUTE == "none":
            fine = None
        elif ROUTE == "fine":
            fine = True
        elif ROUTE == "coarse":
            fine = False
        else:
            tr = time.time()
            fine = bool(model.model.predict_fine_route(inputs["pixel_values"], inputs["pixel_attention_mask"])[0])
            route_s = time.time() - tr
        if fine:
            inputs = prepare(True)
        n_in = int(inputs["input_ids"].shape[1])
        ids = model.generate(**inputs, max_new_tokens=MAX_NEW, do_sample=False)
    dt = time.time() - t
    s1, tot1 = cpu_steal()
    raw = processor.decode(ids[0, n_in:], skip_special_tokens=False).removesuffix(processor.tokenizer.eos_token)
    md, md_err = None, None
    if deser is not None:
        try:
            md = deser.deserialize_str(raw).export_to_markdown()
        except Exception as e:
            md_err = repr(e)[:300]
    rec = dict(model=name, dtype=str(DT).replace("torch.", ""), threads=torch.get_num_threads(), prompt=PROMPT, page=pid,
               seconds=round(dt, 2), route_s=round(route_s, 2), fine=fine, input_tokens=n_in,
               new_tokens=int(ids.shape[1]) - n_in, rss_gb=round(proc.memory_info().rss / 1e9, 2),
               peak_rss_gb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2),
               load_s=round(load_s, 1), params_b=round(nparams / 1e9, 3),
               steal_pct=round(100 * (s1 - s0) / max(1, tot1 - tot0), 1), raw=raw, markdown=md, md_err=md_err)
    with out.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"[{name}] {pid}: {dt:.1f}s, fine={fine}, in {n_in} tok, out {rec['new_tokens']} tok, steal {rec['steal_pct']}%", flush=True)
print("DOCDONE", name, flush=True)
