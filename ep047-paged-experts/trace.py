"""EP047: record every routing decision of a real MoE model (IBM Granite 3.1 1B-A400M, 32 experts, top-8, 24 layers).

Step 1 (gen):   greedy-generate N_NEW tokens for all prompts in one batched generate call (CPU, fp32) -> gens.json
Step 2 (trace): for each prompt, one forward pass over (chat prompt + the model's own answer) with a hook on every
                layer's router. In a causal model the routing of position t only depends on tokens <= t, so this gives
                the same expert choices the model made while writing that answer token by token (decode), without the
                per-token overhead. Output: traces/<id>.npz (prefill: L x T_prompt x 8, decode: L x T_answer x 8).
Why not plain token-by-token decode: this 4-core box is shared; 1 decode token took ~4 s, 16 x 400 tokens = 7 h.
"""
import json, os, sys, time
import numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models/granite-1b-a400m")
OUT = os.path.join(HERE, "traces")
os.makedirs(OUT, exist_ok=True)
N_NEW = int(os.environ.get("N_NEW", "400"))
torch.set_num_threads(int(os.environ.get("THREADS", "1")))  # 1 thread: >3 threads were 8x slower under cgroup throttling
PROMPTS = json.load(open(os.path.join(HERE, "prompts.json")))
mode = sys.argv[1]

tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, dtype=torch.float32).eval()
L = len(model.model.layers)

def chat(p):
    return tok.apply_chat_template([{"role": "user", "content": p["text"]}], add_generation_prompt=True, tokenize=False)

if mode == "gen":
    tok.padding_side = "left"
    texts = [chat(p) for p in PROMPTS]
    b = tok(texts, return_tensors="pt", padding=True)
    t0 = time.time()
    with torch.no_grad():
        out = model.generate(**b, max_new_tokens=N_NEW, do_sample=False)
    dt = time.time() - t0
    gens = []
    for i, p in enumerate(PROMPTS):
        new = out[i, b["input_ids"].shape[1]:].tolist()
        eos = tok.eos_token_id
        if eos in new:
            new = new[:new.index(eos) + 1]
        gens.append(dict(id=p["id"], workload=p["workload"], answer_ids=new, text=tok.decode(new, skip_special_tokens=True)))
    json.dump(dict(seconds=round(dt, 1), n_new=N_NEW, gens=gens), open(os.path.join(HERE, "gens.json"), "w"), indent=1)
    print("gen done", round(dt, 1), "s", [len(g["answer_ids"]) for g in gens])

elif mode == "trace":
    cur = {}
    for i, l in enumerate(model.model.layers):
        l.block_sparse_moe.router.register_forward_hook(lambda m, inp, out, i=i: cur.__setitem__(i, out[2].numpy().astype(np.int8)))
    gens = json.load(open(os.path.join(HERE, "gens.json")))["gens"]
    for p, g in zip(PROMPTS, gens):
        assert p["id"] == g["id"]
        pids = tok(chat(p), return_tensors="pt", add_special_tokens=False)["input_ids"][0].tolist()
        ids = torch.tensor([pids + g["answer_ids"]])
        t0 = time.time()
        with torch.no_grad():
            model(input_ids=ids)
        r = np.stack([cur[i] for i in range(L)], 0)  # (L, T, 8)
        # routing at position t decides the experts used to process token t; the answer's first token is produced
        # by the last prompt position, so decode steps = positions len(pids)-1 .. end-1
        n_p = len(pids)
        np.savez_compressed(os.path.join(OUT, p["id"] + ".npz"), prefill=r[:, :n_p - 1], decode=r[:, n_p - 1:-1])
        print(p["id"], n_p, len(g["answer_ids"]), round(time.time() - t0, 1), "s", flush=True)
