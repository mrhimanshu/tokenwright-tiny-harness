import numpy as np
def simulate(r0, v0, GM, t_end, dt):
    # adaptive RK45 (Dormand-Prince), dense output by stepping exactly to sample times
    def f(s):
        r=s[:2]; d=np.hypot(*r); return np.array([s[2],s[3],-GM*r[0]/d**3,-GM*r[1]/d**3])
    n=int(round(t_end/dt)); t=np.arange(n+1)*dt; P=np.empty((n+1,2)); V=np.empty((n+1,2))
    s=np.array([*r0,*v0],float); P[0]=s[:2]; V[0]=s[2:]; h=dt/10; tol=1e-11
    c=[0,1/5,3/10,4/5,8/9,1,1]; A=[[],[1/5],[3/40,9/40],[44/45,-56/15,32/9],[19372/6561,-25360/2187,64448/6561,-212/729],[9017/3168,-355/33,46732/5247,49/176,-5103/18656],[35/384,0,500/1113,125/192,-2187/6784,11/84]]
    b=np.array([35/384,0,500/1113,125/192,-2187/6784,11/84,0]); bs=np.array([5179/57600,0,7571/16695,393/640,-92097/339200,187/2100,1/40])
    for i in range(1,n+1):
        rem=dt
        while rem>1e-15:
            hh=min(h,rem); K=[]
            for j in range(7):
                K.append(f(s+hh*sum(A[j][q]*K[q] for q in range(j))) if j else f(s))
            K=np.array(K); y5=s+hh*b@K; y4=s+hh*bs@K; err=np.abs(y5-y4).max()
            if err<=tol or hh<1e-12:
                s=y5; rem-=hh
            h=hh*min(5,max(0.2,0.9*(tol/max(err,1e-300))**0.2))
        P[i]=s[:2]; V[i]=s[2:]
    return t,P,V
