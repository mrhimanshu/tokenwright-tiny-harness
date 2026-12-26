"""usage: python -I dump.py <solution.py> <wind> <out.npz>  -> saves positions (float32) + per-frame stretch stats"""
import importlib.util, sys, numpy as np, time
p, wind, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
spec = importlib.util.spec_from_file_location("sol", p); m = importlib.util.module_from_spec(spec); sys.modules["sol"] = m; spec.loader.exec_module(m)
t0 = time.time(); P = np.asarray(m.simulate(4.0, wind, 30), np.float32); secs = time.time() - t0
a = np.linalg.norm(np.diff(P, axis=1), axis=-1) / 0.01 - 1; b = np.linalg.norm(np.diff(P, axis=2), axis=-1) / 0.01 - 1
np.savez_compressed(out, P=P, vstretch=a.astype(np.float32), hstretch=b.astype(np.float32), secs=secs)
print(out, P.shape, "max stretch %.1f%%" % (100 * max(a.max(), b.max())), "secs %.1f" % secs)
