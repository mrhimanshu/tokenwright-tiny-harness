"""CPU wrapper for the authors' unmodified code: the ONLY change is bf16 -> fp32 compute
(CPUs have no fast bf16 matmul; on our 4 vCPUs bf16 ran ~7.5 s per step)."""
import os, sys
os.environ.setdefault("XLA_FLAGS", "--xla_cpu_multi_thread_eigen=true")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "model-carving"))
import jax.numpy as jnp
if os.environ.get("KEEP_BF16") != "1":
    import carving.model.layers as L
    L.BF16 = jnp.float32
from train import main
main()
