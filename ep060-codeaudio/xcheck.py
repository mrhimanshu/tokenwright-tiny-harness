import json, sys, numpy as np, codec, subprocess
svg = open(sys.argv[1]).read()
p = codec.read_params(svg)
js = dict(rate=p["rate"], length=p["length"], hop=p["hop"], frameCount=p["fc"], bins=p["bins"].ravel().tolist(),
          gains=p["gains"].tolist(), edges=p["edges"], noise=[a.tolist() for a in p["noise"]], noiseGain=p["noise_gain"], peakLimit=p["peak_limit"])
json.dump(js, open("/tmp/p.json", "w"))
subprocess.run(["node", "xcheck_js.mjs", "ref/shin.svg", "/tmp/p.json", "/tmp/js.f32"], check=True)
a = np.fromfile("/tmp/js.f32", np.float32); b, _ = codec.render(p)
print("py", len(b), "max abs diff", float(np.max(np.abs(a - b))), "peak", float(np.max(np.abs(b))))
