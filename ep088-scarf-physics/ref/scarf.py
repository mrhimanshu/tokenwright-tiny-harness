import numpy as np
def simulate(duration=4.0, wind_speed=5.0, fps=30):
    R,C,d=144,52,0.01; m=0.15/(R*C); g=9.81
    i,j=np.meshgrid(np.arange(R),np.arange(C),indexing="ij")
    x=np.stack([np.zeros((R,C)),d*j,-d*i],-1).astype(float); v=np.zeros_like(x); pin=x[0].copy()
    nf=int(duration*fps)+1; out=np.empty((nf,R,C,3)); out[0]=x
    sub=40; h=1/fps/sub; rng=np.random.default_rng(0)
    for f in range(1,nf):
        for s in range(sub):
            # wind drag on point, using normal approx: simple linear drag toward wind velocity
            w=np.array([wind_speed,0,0])*(1+0.3*np.sin(2.1*(f/fps)+0.1*j[...,None]*0.0))
            a=np.array([0,0,-g])+ 0.6*(w-v)
            p=x+v*h+a*h*h
            for it in range(12):
                for axis in (0,1):
                    for par in (0,1):
                        if axis==0: A=p[par:-1:2] if par==0 else p[1:-1:2]; B=p[par+1::2] if par==0 else p[2::2]
                        else: A=p[:,par:-1:2] if par==0 else p[:,1:-1:2]; B=p[:,par+1::2] if par==0 else p[:,2::2]
                        n=min(len(A),len(B)) if axis==0 else min(A.shape[1],B.shape[1])
                        if axis==0: A=A[:n];B=B[:n]
                        else: A=A[:,:n];B=B[:,:n]
                        D=B-A; L=np.linalg.norm(D,axis=-1,keepdims=True); corr=(L-d)/np.maximum(L,1e-9)*D*0.5
                        A+=corr; B-=corr  # views -> in place
                p[0]=pin
            v=(p-x)/h; x=p
        out[f]=x
    return out
