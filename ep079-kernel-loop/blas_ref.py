import os, sys, json, time
os.environ["OPENBLAS_NUM_THREADS"]="1"; os.environ["OMP_NUM_THREADS"]="1"
import numpy as np
n=int(sys.argv[1]) if len(sys.argv)>1 else 1024
A=np.random.rand(n,n).astype(np.float32); B=np.random.rand(n,n).astype(np.float32)
best=1e9
for _ in range(7):
    t=time.perf_counter(); C=A@B; best=min(best,time.perf_counter()-t)
print(json.dumps({"n":n,"openblas_gflops":round(2*n**3/best/1e9,2)}))
