"""EP078 lab: does Dory's "last-loop KV cache" cost accuracy? Tiny looped transformers on CPU.

Model (Dory-style, scaled down): input block (1 layer) -> ONE shared middle layer run `loops` times
(input injection) -> output block (1 layer). Trained with ordinary causal attention, so in training every
loop pass attends to the SAME loop's keys/values of earlier tokens ("per-loop").

At generation time we compare KV-cache modes:
  perloop     : one cache per loop pass of the middle layer (exact; memory grows with loops)
  lastloop    : ONE cache for the middle layer holding only the final loop's K/V of earlier tokens
                (Dory sec. 6.1: earlier-loop queries see final-loop keys/values). Prompt prefilled in parallel.
  lastloop_stream : same, but the prompt is also fed one token at a time (like chunked/streamed prefill).
Sanity: perloop decoding must equal full recompute.

Tasks (fresh random examples every batch, nothing to memorise):
  chain : running arithmetic mod 7. d0 o1 b1 ... o8 b8 = r1 r2 r3 r4, each r applies TWO more ops.
  lookup: N key->value pairs, then 4 query keys, then the 4 values. N in {8, 16, 24} (context length).
"""
import argparse, json, time, math, random, sys, os
import torch, torch.nn as nn, torch.nn.functional as F

p = argparse.ArgumentParser()
p.add_argument("--task", choices=["chain", "lookup"], required=True)
p.add_argument("--arch", default="elastic")    # elastic = random loops {1,2,4} in training (Dory); f4 = always 4
p.add_argument("--seed", type=int, default=0)
p.add_argument("--steps", type=int, default=8000)
p.add_argument("--d", type=int, default=64)
p.add_argument("--bs", type=int, default=128)
p.add_argument("--lr", type=float, default=1e-3)
p.add_argument("--threads", type=int, default=1)
p.add_argument("--neval", type=int, default=1000)
p.add_argument("--out", default="results.jsonl")
p.add_argument("--kops", type=int, default=8)
p.add_argument("--per", type=int, default=2)
p.add_argument("--fill", type=int, default=0)   # chain: random filler tokens before the problem (context length), train 0..fill
a = p.parse_args()
torch.set_num_threads(a.threads)
torch.manual_seed(a.seed); random.seed(a.seed)

# ---------------- data ----------------
M = 7
if a.task == "chain":
    KOPS, PER = a.kops, a.per
    NOUT_T = KOPS // PER
    PLUS, TIMES, EQ = M, M + 1, M + 2
    NFILL = 10 if a.fill else 0
    VOCAB = M + 3 + NFILL
    TMAX = a.fill + 1 + 2 * KOPS + 1 + NOUT_T

    def batch(bs, n=None, g=None):
        d0 = torch.randint(0, M, (bs,), generator=g)
        ops = torch.randint(0, 2, (bs, KOPS), generator=g)
        dig = torch.randint(0, M, (bs, KOPS), generator=g)
        dig = torch.where(ops == 1, dig % (M - 1) + 1, dig)
        cur = d0.clone(); outs = []
        for t in range(KOPS):
            cur = torch.where(ops[:, t] == 1, (cur * dig[:, t]) % M, (cur + dig[:, t]) % M)
            if t % PER == PER - 1: outs.append(cur.clone())
        prompt = torch.empty((bs, 1 + 2 * KOPS + 1), dtype=torch.long)
        prompt[:, 0] = d0; prompt[:, 1:1 + 2 * KOPS:2] = torch.where(ops == 0, PLUS, TIMES)
        prompt[:, 2:2 + 2 * KOPS:2] = dig; prompt[:, -1] = EQ
        if a.fill:
            if n is None: n = torch.randint(0, a.fill + 1, (1,), generator=g).item()
            prompt = torch.cat([M + 3 + torch.randint(0, NFILL, (bs, n), generator=g), prompt], 1)
        return prompt, torch.stack(outs, 1)
    EVAL_N = [0, a.fill // 2, a.fill] if a.fill else [None]
else:
    NK, NV, NQ = 32, 32, 4
    SEP, EQ = NK + NV, NK + NV + 1
    VOCAB = NK + NV + 2
    NS = [8, 16, 24]
    TMAX = 2 * max(NS) + 1 + NQ + 1 + NQ

    def batch(bs, n=None, g=None):
        if n is None: n = NS[torch.randint(0, len(NS), (1,), generator=g).item()]
        keys = torch.argsort(torch.rand(bs, NK, generator=g), 1)[:, :n]          # distinct keys
        vals = torch.randint(0, NV, (bs, n), generator=g)
        qi = torch.argsort(torch.rand(bs, n, generator=g), 1)[:, :NQ]           # distinct queried pairs
        pr = torch.empty((bs, 2 * n), dtype=torch.long)
        pr[:, 0::2] = keys; pr[:, 1::2] = NK + vals
        q = torch.gather(keys, 1, qi); ans = NK + torch.gather(vals, 1, qi)
        prompt = torch.cat([pr, torch.full((bs, 1), SEP), q, torch.full((bs, 1), EQ)], 1)
        return prompt, ans
    EVAL_N = NS

# ---------------- model ----------------
class Block(nn.Module):
    def __init__(s, d, h=4):
        super().__init__()
        s.h, s.dh = h, d // h
        s.n1 = nn.LayerNorm(d); s.qkv = nn.Linear(d, 3 * d); s.o = nn.Linear(d, d)
        s.n2 = nn.LayerNorm(d); s.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))

    def forward(s, x, past=None):
        """x: (B,T,d). past: (k,v) of earlier tokens, each (B,h,P,dh) or None.
        Returns output and this call's own (k,v). Causal within x; x sees all of past."""
        B, T, d = x.shape
        q, k, v = s.qkv(s.n1(x)).view(B, T, 3, s.h, s.dh).permute(2, 0, 3, 1, 4)
        if past is not None:
            K = torch.cat([past[0], k], 2); V = torch.cat([past[1], v], 2); P = past[0].shape[2]
        else:
            K, V, P = k, v, 0
        mask = torch.ones(T, P + T, dtype=torch.bool).tril(P)
        y = F.scaled_dot_product_attention(q, K, V, attn_mask=mask)
        x = x + s.o(y.transpose(1, 2).reshape(B, T, d))
        return x + s.ff(s.n2(x)), (k, v)

def cat_kv(a_, b_):
    return b_ if a_ is None else (torch.cat([a_[0], b_[0]], 2), torch.cat([a_[1], b_[1]], 2))

class Net(nn.Module):
    def __init__(s, d):
        super().__init__()
        s.emb = nn.Embedding(VOCAB, d); s.pos = nn.Parameter(torch.randn(TMAX, d) * 0.02)
        s.inp, s.mid, s.outb = Block(d), Block(d), Block(d)
        s.norm = nn.LayerNorm(d); s.head = nn.Linear(d, VOCAB)

    def forward(s, x, loops, cache=None, mode="perloop", start=0):
        """Full causal forward if cache is None (training / exact recompute).
        With a cache dict: process x (new tokens at absolute positions start..) against cached K/V and
        append to the cache according to `mode`."""
        h = s.emb(x) + s.pos[start:start + x.shape[1]]
        c = cache if cache is not None else {}
        get = (lambda key: c.get(key)) if cache is not None else (lambda key: None)
        h, kv = s.inp(h, get("in")); new = {"in": kv}
        h0 = h
        for i in range(loops):
            key = f"mid{i}" if mode == "perloop" else "mid"
            h, kv = s.mid(h if i == 0 else h + h0, get(key))
            if mode == "perloop": new[key] = kv
            elif i == loops - 1: new["mid"] = kv            # last-loop: only the final pass is kept
        h, kv = s.outb(h, get("out")); new["out"] = kv
        if cache is not None:
            for key, kv in new.items(): cache[key] = cat_kv(cache.get(key), kv)
        return s.head(s.norm(h))

def kv_floats(cache):
    return sum(k.numel() + v.numel() for k, v in cache.values())

@torch.no_grad()
def generate(net, prompt, nout, loops, mode):
    """Greedy decode nout tokens. Returns tokens (B,nout) and KV floats per sequence at the end."""
    B, P = prompt.shape
    if mode == "recompute":
        seq = prompt
        for _ in range(nout):
            nxt = net(seq, loops)[:, -1].argmax(-1, keepdim=True); seq = torch.cat([seq, nxt], 1)
        return seq[:, P:], 0
    cache = {}
    cm = "perloop" if mode == "perloop" else "lastloop"
    if mode == "lastloop_stream":
        for t in range(P):
            logits = net(prompt[:, t:t + 1], loops, cache, cm, start=t)
    else:
        logits = net(prompt, loops, cache, cm, start=0)
    nxt = logits[:, -1].argmax(-1, keepdim=True); outs = [nxt]
    for j in range(1, nout):
        logits = net(nxt, loops, cache, cm, start=P + j - 1)
        nxt = logits[:, -1].argmax(-1, keepdim=True); outs.append(nxt)
    return torch.cat(outs, 1), kv_floats(cache) / B

# ---------------- train ----------------
net = Net(a.d)
nparam = sum(q.numel() for q in net.parameters())
train_loops = [1, 2, 4] if a.arch == "elastic" else [4]
opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=0.01)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / 200) * (1.0 if i < 0.7 * a.steps else 0.5 * (1 + math.cos(math.pi * (i - 0.7 * a.steps) / (0.3 * a.steps)))))
t0 = time.time()
for i in range(a.steps):
    prompt, ans = batch(a.bs)
    seq = torch.cat([prompt, ans], 1)
    L = random.choice(train_loops)
    logits = net(seq[:, :-1], L)
    P, n = prompt.shape[1], ans.shape[1]
    loss = F.cross_entropy(logits[:, P - 1:].reshape(-1, VOCAB), ans.reshape(-1))   # loss on answers only
    opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
    if i % 500 == 0:
        print(f"{a.task} {a.arch} s{a.seed} step {i} L{L} loss {loss.item():.3f} {time.time()-t0:.0f}s", file=sys.stderr, flush=True)
train_s = time.time() - t0

# ---------------- eval ----------------
net.eval()
modes = ["recompute", "perloop", "lastloop", "lastloop_stream"]
with torch.no_grad():
    for L in [1, 2, 4, 8]:
        for n in EVAL_N:
            g = torch.Generator().manual_seed(999 + (n or 0))
            prompt, ans = batch(a.neval, n=n, g=g)
            preds = {}
            for mode in modes:
                t1 = time.time()
                out, kvf = generate(net, prompt, ans.shape[1], L, mode)
                preds[mode] = out
                tok = (out == ans).float()
                row = dict(task=a.task, arch=a.arch, kops=a.kops if a.task == "chain" else None, fill=a.fill, per=a.per if a.task == "chain" else None, seed=a.seed, loops=L, n=n, mode=mode, steps=a.steps, d=a.d,
                           params=nparam, train_s=round(train_s, 1), neval=a.neval,
                           acc_all=(tok.min(1).values).mean().item(),               # whole answer right
                           acc_tok=tok.mean().item(),
                           acc_pos=[round(x, 4) for x in tok.mean(0).tolist()],      # per answer position
                           kv_floats_per_seq=kvf, gen_s=round(time.time() - t1, 3))
                if mode != "recompute":
                    row["agree_with_exact"] = (out == preds["recompute"]).float().mean().item()
                with open(a.out, "a") as f: f.write(json.dumps(row) + "\n")
            print(f"L{L} n{n} " + " ".join(f"{m}:{(preds[m]==ans).all(1).float().mean():.3f}" for m in modes), file=sys.stderr, flush=True)
print("DONE", file=sys.stderr)
