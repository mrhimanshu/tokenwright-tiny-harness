"""EP047 analysis: replay the recorded routing through expert caches.

Cache model = SGLang Paged Experts' default: K resident experts per layer, LRU eviction, warmed by the prompt (prefill),
misses counted during decode (the answer). Baselines: uniform random routing (same top-8, same lengths), frozen hot set,
and Belady's optimal cache (knows the future, lower bound on misses).
Writes results.jsonl (one row per measurement) and summary.json, prints DATA tables.
"""
import json, os, glob, itertools
from collections import OrderedDict, defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
E, TOPK = 32, 8
KS = [8, 12, 16, 20, 24, 28]
rng = np.random.default_rng(47)

P = json.load(open(os.path.join(HERE, "prompts.json")))
T = {}
for p in P:
    z = np.load(os.path.join(HERE, "traces", p["id"] + ".npz"))
    T[p["id"]] = dict(w=p["workload"], pre=z["prefill"].astype(int), dec=z["decode"].astype(int))
L = next(iter(T.values()))["dec"].shape[0]
WL = ["prose", "code", "math", "multilingual"]
rows = []

def lru_misses(pre, dec, K):
    """pre/dec: (T, 8) expert ids for one layer. returns misses during dec (count) and accesses."""
    c = OrderedDict()
    def step(ex, count):
        m = 0
        need = set(int(e) for e in ex)
        for e in need:
            if e in c:
                c.move_to_end(e)
            else:
                m += 1
                if len(c) >= K:  # evict LRU that this step does not need
                    for old in c:
                        if old not in need:
                            del c[old]; break
                c[e] = True
        return m if count else 0
    for ex in pre:
        step(ex, False)
    miss = sum(step(ex, True) for ex in dec)
    return miss, dec.shape[0] * TOPK

def belady_misses(pre, dec, K):
    seq = [set(map(int, ex)) for ex in np.concatenate([pre, dec])]
    n_pre = pre.shape[0]
    nxt = [dict() for _ in seq]  # next use index after t for each expert
    last = {}
    for t in range(len(seq) - 1, -1, -1):
        nxt[t] = dict(last)
        for e in seq[t]:
            last[e] = t
    c, miss = set(), 0
    for t, need in enumerate(seq):
        for e in need:
            if e not in c:
                if t >= n_pre: miss += 1
                if len(c) >= K:
                    cand = [x for x in c if x not in need]
                    far = max(cand, key=lambda x: nxt[t].get(x, 10**9))
                    c.remove(far)
                c.add(e)
    return miss

def uniform_trace(n):
    return np.stack([rng.choice(E, TOPK, replace=False) for _ in range(n)])

# ---------- 1. consecutive-token reuse ----------
reuse = defaultdict(list)
for pid, t in T.items():
    d = t["dec"]
    for l in range(L):
        a = d[l]
        ov = [len(set(a[i]) & set(a[i - 1])) / TOPK for i in range(1, len(a))]
        reuse[t["w"]].append(np.mean(ov)); reuse["all"].append(np.mean(ov))
        rows.append(dict(kind="reuse", id=pid, w=t["w"], layer=l, value=float(np.mean(ov))))
reuse_s = {k: float(np.mean(v)) for k, v in reuse.items()}
# per-layer reuse (all prompts)
reuse_layer = [float(np.mean([r["value"] for r in rows if r["kind"] == "reuse" and r["layer"] == l])) for l in range(L)]

# ---------- 2. LRU miss rate vs K, vs uniform & Belady ----------
miss = {}
for K in KS:
    tot = defaultdict(lambda: [0, 0, 0, 0])  # lru miss, acc, uniform miss, belady miss
    for pid, t in T.items():
        for l in range(L):
            m, acc = lru_misses(t["pre"][l], t["dec"][l], K)
            um, _ = lru_misses(uniform_trace(t["pre"].shape[1]), uniform_trace(t["dec"].shape[1]), K)
            bm = belady_misses(t["pre"][l], t["dec"][l], K) if K in (8, 16, 24) else None
            for key in (t["w"], "all"):
                tot[key][0] += m; tot[key][1] += acc; tot[key][2] += um
                if bm is not None: tot[key][3] += bm
            rows.append(dict(kind="lru", id=pid, w=t["w"], layer=l, K=K, miss=m, acc=acc, uniform_miss=um, belady_miss=bm))
    miss[K] = {k: dict(lru=v[0] / v[1], uniform=v[2] / v[1], belady=(v[3] / v[1] if K in (8, 16, 24) else None),
                       copies_per_token=v[0] / (v[1] / TOPK) ) for k, v in tot.items()}
    # copies_per_token above is per layer; x L for the whole model
    for k in miss[K]:
        miss[K][k]["copies_per_token_model"] = miss[K][k]["copies_per_token"] * L

# ---------- 3. frozen hot set (pinned top-K by frequency) ----------
def hot_hit(fit_ids, test_id, K):
    hits = acc = 0
    for l in range(L):
        cnt = np.zeros(E)
        for f in fit_ids:
            np.add.at(cnt, T[f]["dec"][l].ravel(), 1)
        hot = set(np.argsort(-cnt)[:K])
        d = T[test_id]["dec"][l].ravel()
        hits += sum(int(e) in hot for e in d); acc += len(d)
    return hits / acc
frozen = {}
for K in (12, 16, 20):
    own, other, same_w = [], [], []
    for pid, t in T.items():
        own.append(hot_hit([pid], pid, K))
        others = [q for q in T if T[q]["w"] != t["w"]]
        other.append(hot_hit(others, pid, K))
        sw = [q for q in T if T[q]["w"] == t["w"] and q != pid]
        same_w.append(hot_hit(sw, pid, K))
    frozen[K] = dict(own_trace=float(np.mean(own)), same_workload_other_prompts=float(np.mean(same_w)),
                     other_workloads=float(np.mean(other)), lru=1 - miss[K]["all"]["lru"])

# ---------- 4. experts touched per layer ----------
touched = {}
for pid, t in T.items():
    touched[pid] = float(np.mean([len(set(t["dec"][l].ravel())) for l in range(L)]))
touched_w = {w: float(np.mean([len(set(np.concatenate([T[q]["dec"][l].ravel() for q in T if T[q]["w"] == w]))) for l in range(L)])) for w in WL}
touched_all = float(np.mean([len(set(np.concatenate([T[q]["dec"][l].ravel() for q in T]))) for l in range(L)]))
# share of accesses that go to the 8 busiest experts of a layer (per prompt)
top8_share = float(np.mean([np.sort(np.bincount(t["dec"][l].ravel(), minlength=E))[::-1][:8].sum() / t["dec"][l].size for t in T.values() for l in range(L)]))
top8_share_all = float(np.mean([np.sort(np.bincount(np.concatenate([t["dec"][l].ravel() for t in T.values()]), minlength=E))[::-1][:8].sum() / sum(t["dec"][l].size for t in T.values()) for l in range(L)]))

# ---------- 5. reuse distance (in accesses, like the blog) ----------
dists = []
for t in T.values():
    for l in range(L):
        last = {}
        for i, e in enumerate(t["dec"][l].ravel()):
            if e in last: dists.append(i - last[e])
            last[e] = i
dists = np.array(dists)
udists = []
for _ in range(16):
    u = uniform_trace(400).ravel(); last = {}
    for i, e in enumerate(u):
        if e in last: udists.append(i - last[e])
        last[e] = i
reuse_dist = dict(median=float(np.median(dists)), p90=float(np.percentile(dists, 90)), p99=float(np.percentile(dists, 99)),
                  uniform_median=float(np.median(udists)))

# ---------- 6. batch of 4 users (one per workload), decoding in step ----------
def batch_run(ids, K):
    n = min(T[i]["dec"].shape[1] for i in ids)
    m = acc = 0; union = []
    for l in range(L):
        c = OrderedDict()
        # warm with the prompts, interleaved
        npre = min(T[i]["pre"].shape[1] for i in ids)
        for s in range(npre):
            need = set(int(e) for i in ids for e in T[i]["pre"][l][s])
            for e in need:
                if e in c: c.move_to_end(e)
                else:
                    c[e] = True
                    while len(c) > max(K, len(need)):
                        for old in c:
                            if old not in need: del c[old]; break
        for s in range(n):
            need = set(int(e) for i in ids for e in T[i]["dec"][l][s])
            union.append(len(need))
            for e in need:
                if e in c: c.move_to_end(e)
                else:
                    m += 1; c[e] = True
                    while len(c) > max(K, len(need)):
                        for old in c:
                            if old not in need: del c[old]; break
            acc += 1
    return m / acc, float(np.mean(union))  # copies per layer-step, mean union size
batch = {}
groups = [[f"prose{k}", f"code{k}", f"math{k}", f"lang{k}"] for k in (1, 2, 3, 4)]
for K in (8, 16, 24):
    single_copies = miss[K]["all"]["copies_per_token"]
    b = [batch_run(g, K) for g in groups]
    batch[K] = dict(single_user_copies_per_layer_step=single_copies,
                    four_users_copies_per_layer_step=float(np.mean([x[0] for x in b])),
                    four_users_mean_union=float(np.mean([x[1] for x in b])),
                    four_users_copies_per_user_token=float(np.mean([x[0] for x in b])) / 4)
for g in groups:
    rows.append(dict(kind="batch_group", ids=g))

# ---------- 7. bytes ----------
expert_params = 3 * 1024 * 512  # gate, up (1024x512 each) + down (512x1024)
bytes_bf16 = expert_params * 2

summary = dict(model="ibm-granite/granite-3.1-1b-a400m-instruct", E=E, top_k=TOPK, layers=L,
               prompts=len(T), decode_tokens=int(sum(t["dec"].shape[1] for t in T.values())),
               prefill_tokens=int(sum(t["pre"].shape[1] for t in T.values())),
               routing_decisions=int(sum(t["dec"].size + t["pre"].size for t in T.values())),
               reuse=reuse_s, reuse_uniform=TOPK / E, reuse_by_layer=reuse_layer,
               miss=miss, frozen=frozen, touched_per_prompt=touched, touched_per_workload=touched_w, touched_all=touched_all,
               top8_share_one_prompt=top8_share, top8_share_all_prompts=top8_share_all,
               reuse_distance=reuse_dist, batch=batch, expert_bytes_bf16=bytes_bf16)
json.dump(summary, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
with open(os.path.join(HERE, "results.jsonl"), "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")

print(f"prompts {len(T)}, decode tokens {summary['decode_tokens']}, routing decisions {summary['routing_decisions']:,}")
print("reuse (share of experts also used by previous token):", {k: round(v, 3) for k, v in reuse_s.items()}, "uniform", TOPK / E)
print("reuse by layer:", [round(x, 2) for x in reuse_layer])
print("K | LRU miss (all) | uniform | Belady | concentration | copies/token (model) | by workload LRU")
for K in KS:
    a = miss[K]["all"]
    print(K, f"{a['lru']:.3f}", f"{a['uniform']:.3f}", a['belady'] and f"{a['belady']:.3f}", f"{a['uniform']/max(a['lru'],1e-9):.1f}x",
          f"{a['copies_per_token_model']:.1f}", {w: round(miss[K][w]['lru'], 3) for w in WL})
print("frozen hot set hit rate:", json.dumps(frozen, indent=0))
print("touched per prompt (mean):", round(np.mean(list(touched.values())), 1), "per workload:", {k: round(v, 1) for k, v in touched_w.items()}, "all:", round(touched_all, 1))
print("top-8 experts' share of accesses: one prompt", round(top8_share, 3), "all prompts", round(top8_share_all, 3))
print("reuse distance:", reuse_dist)
print("batch of 4:", json.dumps(batch, indent=0))
print("expert size bf16 MB:", bytes_bf16 / 1e6)
