import numpy as np
def simulate(theta0, L, t_end, dt=0.01):
    g=9.81; n=int(round(t_end/dt)); t=np.arange(n+1)*dt; out=np.empty(n+1)
    def f(s): return np.array([s[1], -g/L*np.sin(s[0])])
    s=np.array([theta0,0.0]); out[0]=theta0; sub=20; h=dt/sub
    for i in range(1,n+1):
        for _ in range(sub):
            k1=f(s);k2=f(s+h/2*k1);k3=f(s+h/2*k2);k4=f(s+h*k3); s=s+h/6*(k1+2*k2+2*k3+k4)
        out[i]=s[0]
    return t,out
