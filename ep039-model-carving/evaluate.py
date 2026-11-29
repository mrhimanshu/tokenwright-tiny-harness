"""Per finished run: test bpb (enwik8 last 5 MB, 4096 x 128 bytes), FLOPs/token (authors' Budget formula),
and paired forward-pass timing full graph vs kept graph (batch 1 and batch 32, seq 128)."""
import os, sys, json, pickle, time, random, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "model-carving"))
import jax, jax.numpy as jnp, numpy as np, yaml
import carving.model.layers as L
L.BF16 = jnp.float32
from carving.model.config import ModelConfig
from carving.model.transformer import Transformer
from carving.carver import all_units
from carving.training.data import sequences

run = sys.argv[1]; cfgp = sys.argv[2]; carved = "carved" in run
cfg = yaml.safe_load(open(cfgp))
mc = ModelConfig(**cfg["model"], carving=carved)
params = pickle.load(open(os.path.join(run, "final_params.pkl"), "rb"))
units = all_units(mc.loops, mc.n_layer)
if carved:
    cj = json.load(open(os.path.join(run, "carved.json")))
    kept = frozenset(tuple(u) for u in cj["kept"])
    gates = jnp.asarray(np.array(cj["gates"], np.float32).reshape(mc.loops, mc.n_layer, 2))
else:
    kept, gates = None, None
model = Transformer(mc, kept)
test = np.memmap("data/test.bin", dtype=np.uint32, mode="r")
x, y = sequences(test, 0, 4096, mc.seq_len)
f = jax.jit(lambda p, a, b: model.apply({"params": p}, a, b, gates)[0])
tot = 0.0
for i in range(0, 4096, 256):
    tot += float(f(params, jnp.asarray(x[i:i+256]), jnp.asarray(y[i:i+256])))
bpb = tot / 16 / math.log(2)
d, T, V = mc.n_embd, mc.seq_len, mc.vocab_size
sub = {"attn": 24 * d * d + 12 * d * T, "mlp": 48 * d * d}
k = kept if kept is not None else frozenset(units)
flops = 6 * V * d + sum(sub[u[2]] for u in k)
full = 6 * V * d + sum(sub[u[2]] for u in units)
out = {"run": run, "carved": carved, "test_bpb": bpb, "kept": len(k), "of": len(units),
       "kept_units": sorted([list(u) for u in k]), "flops_ratio": flops / full}
if carved:
    out["gates"] = cj["gates"]; out["steps"] = cj["steps"]
json.dump(out, open(os.path.join(run, "eval.json"), "w"), indent=1)
print(json.dumps({kk: v for kk, v in out.items() if kk not in ("kept_units", "gates")}))
