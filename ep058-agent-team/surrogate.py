"""A fast 'surrogate' drag predictor, fit the way real ones are: a full quadratic model (45 terms) by least squares on
150 simulated designs. Like DrivAerML (500 ordinary car shapes), the training designs are ordinary ones: every knob
within +-0.6. Deterministic (seed 58)."""
import numpy as np
from itertools import combinations_with_replacement
from car import evaluate, KNOBS
LIM = 0.6
_rng = np.random.default_rng(58)
_X = _rng.uniform(-LIM, LIM, (150, 8))
_y = np.array([evaluate(dict(zip(KNOBS, r)))["drag"] for r in _X])
_P = list(combinations_with_replacement(range(8), 2))
def _feats(X):
    X = np.atleast_2d(X)
    return np.hstack([np.ones((len(X), 1)), X] + [X[:, [i]] * X[:, [j]] for i, j in _P])
_w, *_ = np.linalg.lstsq(_feats(_X), _y, rcond=None)
def predict(x):
    a = np.array([max(-1, min(1, float(x.get(k, 0.0)))) for k in KNOBS])
    return round(float((_feats(a) @ _w)[0]), 2)
def test_error(lim, n=1000, seed=7):
    r = np.random.default_rng(seed); X = r.uniform(-lim, lim, (n, 8))
    t = np.array([evaluate(dict(zip(KNOBS, a)))["drag"] for a in X]); p = _feats(X) @ _w
    return round(float(np.mean(np.abs(p - t) / t) * 100), 3)
if __name__ == "__main__":
    print("err in-range %", test_error(LIM), "err full range %", test_error(1.0)); print("base pred", predict({}))
    r = np.random.default_rng(1); best = None
    for _ in range(50000):
        a = r.uniform(-1, 1, 8); p = predict(dict(zip(KNOBS, a)))
        if best is None or p < best[0]: best = (p, a)
    print("surrogate min (random)", best[0], "true there", evaluate(dict(zip(KNOBS, best[1])))["drag"], np.round(best[1],2))
