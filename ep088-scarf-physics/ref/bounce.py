import numpy as np
def simulate(h0, e, t_end, dt=0.001):
    g=9.81; n=int(round(t_end/dt)); t=np.arange(n+1)*dt; y=np.zeros(n+1)
    t1=np.sqrt(2*h0/g)
    # piecewise analytic
    events=[(0.0,h0,0.0)]  # (start time, y, v)
    ts=t1; v=e*g*t1
    while v>1e-6 and ts<t_end:
        events.append((ts,0.0,v)); ts+=2*v/g; v*=e
    rest=ts
    for i,tt in enumerate(t):
        if tt>=rest and len(events)>0 and tt>=events[-1][0]+2*events[-1][2]/g and events[-1][0]>0: y[i]=0; continue
        k=max(j for j,ev in enumerate(events) if ev[0]<=tt); s,y0,v0=events[k]; d=tt-s
        y[i]=max(0.0,y0+v0*d-0.5*g*d*d)
    return t,y
