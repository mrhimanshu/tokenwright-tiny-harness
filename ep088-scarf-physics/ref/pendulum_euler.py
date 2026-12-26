import numpy as np
def simulate(theta0, L, t_end, dt=0.01):
    n=int(round(t_end/dt)); t=np.arange(n+1)*dt; th=[theta0]; w=0.0; x=theta0
    for i in range(n):
        w,x = w-9.81/L*np.sin(x)*dt, x+w*dt; th.append(x)
    return t,np.array(th)
