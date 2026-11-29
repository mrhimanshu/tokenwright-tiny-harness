"""Paired, shuffled forward-pass timing: each carved run's kept graph vs the same-seed full-depth graph.
Next-token generation proxy: forward of batch B x seq 128 (no KV cache in the authors' code). 30 rounds, order shuffled per round."""
import os, sys, json, pickle, time, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "model-carving"))
import jax, jax.numpy as jnp, numpy as np, yaml
import carving.model.layers as L
L.BF16 = jnp.float32
from carving.model.config import ModelConfig
from carving.model.transformer import Transformer

res = []
for s in (0, 1, 2):
    cfg = yaml.safe_load(open(f"configs/tiny_s{s}.yaml"))
    fns = {}
    for mode in ("full", "carved"):
        run = f"runs/s{s}_{mode}"
        if not os.path.exists(run + "/final_params.pkl"):
            continue
        mc = ModelConfig(**cfg["model"], carving=(mode == "carved"))
        p = pickle.load(open(run + "/final_params.pkl", "rb"))
        if mode == "carved":
            cj = json.load(open(run + "/carved.json")); kept = frozenset(tuple(u) for u in cj["kept"])
            g = jnp.asarray(np.array(cj["gates"], np.float32).reshape(mc.loops, mc.n_layer, 2))
        else:
            kept, g = None, None
        m = Transformer(mc, kept)
        fns[mode] = (jax.jit(lambda p, x, m=m, g=g: m.apply({"params": p}, x, x, g)[0]), p)
    if len(fns) < 2:
        continue
    for B in (1, 32):
        x = jnp.asarray(np.random.default_rng(0).integers(0, 256, (B, 128)), jnp.int32)
        for mode in fns: fns[mode][0](fns[mode][1], x).block_until_ready()
        t = {"full": [], "carved": []}
        for r in range(30):
            order = list(fns); random.shuffle(order)
            for mode in order:
                f, p = fns[mode]; t0 = time.perf_counter()
                for _ in range(5): f(p, x).block_until_ready()
                t[mode].append((time.perf_counter() - t0) / 5)
        row = {"seed": s, "batch": B, "full_ms": 1000 * float(np.median(t["full"])), "carved_ms": 1000 * float(np.median(t["carved"]))}
        row["speedup"] = row["full_ms"] / row["carved_ms"]
        print(json.dumps(row)); res.append(row)
json.dump(res, open("results/speed.json", "w"), indent=1)
