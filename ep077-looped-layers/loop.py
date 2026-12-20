"""EP077 lab: tiny looped vs plain transformers on CPU.

Architecture (like Dory/Inkling, scaled down): input block (1 layer) -> middle block (1 layer)
run `loops` times with SHARED weights -> output block (1 layer). "plain6" = 6 unique layers
(same compute as loops=4, more parameters).

Tasks
- hops  (reasoning): 16 random pairs "x->y" (a permutation), then [Q] start k: follow k hops (k=1..4).
          Fresh random permutation every example, so nothing can be memorised.
- facts (knowledge): a FIXED random table entity x relation -> value; train and test on the table
          (pure memorisation: nothing to reason about).
"""
import argparse, json, time, math, random, sys
import torch, torch.nn as nn, torch.nn.functional as F

p = argparse.ArgumentParser()
p.add_argument("--task", choices=["hops", "facts"], required=True)
p.add_argument("--arch", required=True)  # loop1 loop2 loop4 plain6 loopR
p.add_argument("--seed", type=int, default=0)
p.add_argument("--steps", type=int, default=3000)
p.add_argument("--d", type=int, default=64)
p.add_argument("--bs", type=int, default=128)
p.add_argument("--lr", type=float, default=2e-3)
p.add_argument("--threads", type=int, default=1)
p.add_argument("--n_ent", type=int, default=400)
p.add_argument("--n_rel", type=int, default=8)
p.add_argument("--out", default="results.jsonl")
a = p.parse_args()
torch.set_num_threads(a.threads)
torch.manual_seed(a.seed); random.seed(a.seed)

# ---------------- data ----------------
import os
M = 7          # arithmetic mod 7
K = int(os.environ.get("KMAX", "6"))   # up to K operations
if a.task == "hops":   # "chain" reasoning task: d0 op1 d1 op2 d2 ... left to right, mod 7
    PLUS, TIMES, PAD = M, M + 1, M + 2
    VOCAB = M + 3
    T = 2 * K + 1

    def batch(bs, hops=None, g=None):
        k = torch.randint(1, K + 1, (bs,), generator=g) if hops is None else torch.full((bs,), hops)
        d0 = torch.randint(0, M, (bs,), generator=g)
        ops = torch.randint(0, 2, (bs, K), generator=g)                 # 0 plus, 1 times
        dig = torch.randint(0, M, (bs, K), generator=g)
        dig = torch.where(ops == 1, dig % (M - 1) + 1, dig)             # multipliers 1..6 (no x0)
        cur = d0.clone()
        for t in range(K):
            nv = torch.where(ops[:, t] == 1, (cur * dig[:, t]) % M, (cur + dig[:, t]) % M)
            cur = torch.where(k > t, nv, cur)
        full = torch.empty((bs, T), dtype=torch.long)
        full[:, 0] = d0; full[:, 1::2] = torch.where(ops == 0, PLUS, TIMES); full[:, 2::2] = dig
        ln = 2 * k + 1                                                  # right-align, pad left
        src = torch.arange(T)[None, :] - (T - ln)[:, None]
        seq = torch.where(src >= 0, torch.gather(full, 1, src.clamp(min=0)), torch.full_like(full, PAD))
        return seq, cur, k
else:  # facts: entity = two "syllable" tokens, so per-entity facts can't hide in one embedding
    S = a.n_ent                      # syllables per slot; entities = S*S
    VOCAB = 2 * S + a.n_rel
    NV = 64
    T = 3
    tg = torch.Generator().manual_seed(1234)   # SAME table for every seed/arch
    TABLE = torch.randint(0, NV, (S, S, a.n_rel), generator=tg)

    def batch(bs, hops=None, g=None):
        e1 = torch.randint(0, S, (bs,), generator=g); e2 = torch.randint(0, S, (bs,), generator=g)
        r = torch.randint(0, a.n_rel, (bs,), generator=g)
        x = torch.stack([e1, S + e2, 2 * S + r], 1)
        return x, TABLE[e1, e2, r], torch.zeros(bs, dtype=torch.long)

NOUT = M if a.task == "hops" else 64

# ---------------- model ----------------
class Block(nn.Module):
    def __init__(s, d, h=4):
        super().__init__()
        s.n1 = nn.LayerNorm(d); s.att = nn.MultiheadAttention(d, h, batch_first=True)
        s.n2 = nn.LayerNorm(d); s.ff = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(), nn.Linear(4 * d, d))
    def forward(s, x):
        y = s.n1(x); x = x + s.att(y, y, y, need_weights=False)[0]
        return x + s.ff(s.n2(x))

class Net(nn.Module):
    def __init__(s, d, arch):
        super().__init__()
        s.emb = nn.Embedding(VOCAB, d); s.pos = nn.Parameter(torch.randn(T, d) * 0.02)
        s.u = arch.startswith("u")          # u1/u2/u4/u8: ONE shared layer, run n times (no separate in/out blocks)
        if arch.startswith("plain"):
            s.blocks = nn.ModuleList([Block(d) for _ in range(int(arch[5:]))]); s.mid = None
        elif s.u:
            s.mid = Block(d)
        else:
            s.inp, s.mid, s.outb = Block(d), Block(d), Block(d)
        s.norm = nn.LayerNorm(d); s.head = nn.Linear(d, NOUT)
    def forward(s, x, loops=1):
        h = s.emb(x) + s.pos[: x.shape[1]]
        if s.mid is None:
            for b in s.blocks: h = b(h)
        elif s.u:
            h0 = h
            for i in range(loops): h = s.mid(h if i == 0 else h + h0)
        else:
            h0 = s.inp(h); h = h0
            for i in range(loops): h = s.mid(h if i == 0 else h + h0)   # input injection (each pass sees the first block's output)
            h = s.outb(h)
        return s.head(s.norm(h[:, -1]))

net = Net(a.d, a.arch)
nparam = sum(p.numel() for p in net.parameters())
nparam_body = nparam - net.emb.weight.numel() - net.head.weight.numel() - net.head.bias.numel()
train_loops = {"loop1": [1], "loop2": [2], "loop4": [4], "loopR": [1, 2, 4], "uR": [1, 2, 4]}.get(a.arch)
if train_loops is None:
    train_loops = [int(a.arch[1:])] if a.arch.startswith("u") else [1]
opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=0.0 if a.task == "facts" else 0.01)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / 200) * (1.0 if i < 0.7 * a.steps else 0.5 * (1 + math.cos(math.pi * (i - 0.7 * a.steps) / (0.3 * a.steps)))))

t0 = time.time()
for i in range(a.steps):
    x, y, _ = batch(a.bs)
    L = random.choice(train_loops)
    loss = F.cross_entropy(net(x, L), y)
    opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
    if i % 500 == 0:
        print(f"{a.task} {a.arch} s{a.seed} step {i} loss {loss.item():.3f}", file=sys.stderr, flush=True)
train_s = time.time() - t0

# ---------------- eval ----------------
net.eval()
eval_loops = [1, 2, 4, 8] if a.arch in ("loopR", "uR") else train_loops
g = torch.Generator().manual_seed(999)
res = []
with torch.no_grad():
    for L in eval_loops:
        row = dict(task=a.task, arch=a.arch, seed=a.seed, eval_loops=L, steps=a.steps, d=a.d,
                   params=nparam, params_body=nparam_body, train_s=round(train_s, 1))
        if a.task == "hops":
            for k in range(1, K + 1):
                x, y, _ = batch(2000, hops=k, g=g)
                row[f"acc_h{k}"] = (net(x, L).argmax(1) == y).float().mean().item()
            row["acc"] = sum(row[f"acc_h{k}"] for k in range(1, K + 1)) / K
        else:
            S_ = a.n_ent; idx = torch.arange(S_ * S_ * a.n_rel)
            e1 = idx // (S_ * a.n_rel); e2 = (idx // a.n_rel) % S_; r = idx % a.n_rel
            x = torch.stack([e1, S_ + e2, 2 * S_ + r], 1)
            row["acc"] = (net(x, L).argmax(1) == TABLE[e1, e2, r]).float().mean().item()
            row["n_facts"] = S_ * S_ * a.n_rel
        # inference speed: 256 examples, median of 5
        xb, _, _ = batch(256, g=g); ts = []
        for _ in range(5):
            t1 = time.perf_counter(); net(xb, L); ts.append(time.perf_counter() - t1)
        row["infer_ms_256"] = round(sorted(ts)[2] * 1000, 2)
        res.append(row)
        print(json.dumps(row), flush=True)
with open(a.out, "a") as f:
    for r in res: f.write(json.dumps(r) + "\n")
