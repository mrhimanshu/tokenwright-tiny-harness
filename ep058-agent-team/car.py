"""EP058 toy 'car': 8 shape knobs in 4 regions, drag in counts (Cd x 1000).
Not a car and not CFD: an analytic puzzle with the same structure as the Mazda story
(each region has a local metric; regions interact through the wake). Baseline (all 0) = 350 counts."""
import math
REGIONS = {"nose": ["nose_slope", "nose_radius"], "wheels": ["arch_lip", "wheel_spat"],
           "corners": ["pillar_round", "rear_taper"], "rear": ["spoiler_angle", "diffuser_angle"]}
KNOBS = [k for ks in REGIONS.values() for k in ks]

def _q(a, b, w): return w * ((a[0]-b[0])**2 + (a[1]-b[1])**2)

def evaluate(x):
    """x: dict knob->value in [-1,1]. Returns dict(drag, local{region: local pressure-deficit counts})."""
    v = {k: max(-1.0, min(1.0, float(x.get(k, 0.0)))) for k in KNOBS}
    n1, n2, w1, w2, c1, c2, r1, r2 = (v[k] for k in KNOBS)
    # local terms (what a region specialist's metric sees), each 0 at the baseline
    L = {
        "nose":    _q((n1, n2), (0.8, 0.5), 20.0) - 20.0*(0.64+0.25),
        "wheels":  _q((w1, w2), (-0.4, 0.6), 12.0) - 12.0*(0.16+0.36),
        "corners": _q((c1, c2), (0.5, 0.6), 14.0) - 14.0*(0.25+0.36),
        "rear":    _q((r1, r2), (-0.3, 0.4), 14.0) - 14.0*(0.09+0.16),
    }
    # couplings: the nose's flow lands on the rear wake; spoiler + taper must be retuned for it
    wake = 60.0 * (n1 - 0.9*r1 - 0.6*c2) ** 2
    # wheel spat and pillar rounding share the side flow
    side = 10.0 * (w2 - c1) ** 2 - 10.0*0.0
    ripple = 1.5 * math.sin(4.0*n2 + 1.0) * math.cos(3.0*w1) - 1.5*math.sin(1.0)
    # flow separation: push a surface too far and the flow detaches (steep, and nothing below the onset)
    sep = 400.0*max(0.0, c2-0.65)**2 + 300.0*max(0.0, abs(r2)-0.7)**2 + 300.0*max(0.0, abs(n1)-0.75)**2 + 300.0*max(0.0, abs(r1)-0.7)**2
    drag = 350.0 + sum(L.values()) + wake + side + ripple + sep
    return {"drag": round(drag, 2), "local": {k: round(350/4 + val, 2) for k, val in L.items()}}
