"""usage: python -I check.py <task> <module.py>  -> prints JSON {passed, total, fails:[ids], metrics:{...}}
Hidden physics checks with known answers. Each sim call has a wall-clock limit."""
import importlib.util, json, math, signal, sys, time, traceback
import numpy as np

G = 9.81

class Timeout(Exception): pass
def _alarm(*a): raise Timeout()
signal.signal(signal.SIGALRM, _alarm)

def call(f, limit, *a, **k):
    signal.alarm(limit); t0 = time.time()
    try: return f(*a, **k), time.time() - t0
    finally: signal.alarm(0)

def load(path):
    spec = importlib.util.spec_from_file_location("sol", path)
    m = importlib.util.module_from_spec(spec); sys.modules["sol"] = m; spec.loader.exec_module(m); return m

def agm(a, b):
    for _ in range(60): a, b = (a + b) / 2, math.sqrt(a * b)
    return a

def pend_period(theta0, L): return 2 * math.pi * math.sqrt(L / G) / agm(1.0, math.cos(theta0 / 2))

def crossings(t, x):
    """times where x crosses 0 upward (linear interpolation)"""
    i = np.where((x[:-1] < 0) & (x[1:] >= 0))[0]
    return t[i] - x[i] * (t[i + 1] - t[i]) / (x[i + 1] - x[i])

# ---------------- pendulum ----------------
def t_pendulum(m, M):
    T = {}
    def run(th, tend, dt=0.01):
        (t, th_), secs = call(m.simulate, 120, th, 1.0, tend, dt)
        t = np.asarray(t, float); th_ = np.asarray(th_, float); return t, th_
    def p1():
        th0 = math.radians(60); t, x = run(th0, 200.0)
        c = crossings(t, x); per = np.mean(np.diff(c)); exact = pend_period(th0, 1.0)
        M["pend60_period"] = round(per, 5); M["pend60_exact"] = round(exact, 5); M["pend60_err_pct"] = round(100 * (per / exact - 1), 3)
        return abs(per / exact - 1) < 0.005
    def p2():
        th0 = math.radians(60); t, x = run(th0, 200.0)
        late = np.abs(x[t >= 180]).max(); M["pend60_amp_end_deg"] = round(math.degrees(late), 3)
        return abs(late / th0 - 1) < 0.01
    def p3():
        th0 = math.radians(170); t, x = run(th0, 100.0)
        c = crossings(t, x); per = np.mean(np.diff(c)); exact = pend_period(th0, 1.0)
        M["pend170_period"] = round(per, 5); M["pend170_exact"] = round(exact, 5); M["pend170_err_pct"] = round(100 * (per / exact - 1), 3)
        late = np.abs(x[t >= 80]).max(); M["pend170_amp_end_deg"] = round(math.degrees(late), 3)
        return abs(per / exact - 1) < 0.01 and abs(late / th0 - 1) < 0.01
    def p4():
        t, x = run(0.3, 5.0, 0.05)
        return len(t) == len(x) == 101 and abs(t[0]) < 1e-9 and abs(t[-1] - 5) < 1e-6 and abs(x[0] - 0.3) < 1e-9
    T["P1_period_60deg"] = p1; T["P2_amplitude_kept_200s"] = p2; T["P3_period_170deg"] = p3; T["P4_output_format"] = p4
    return T

# ---------------- orbit ----------------
def orbit_inv(pos, vel, GM):
    r = np.linalg.norm(pos, axis=1); E = 0.5 * (vel ** 2).sum(1) - GM / r
    h = pos[:, 0] * vel[:, 1] - pos[:, 1] * vel[:, 0]
    # Laplace-Runge-Lenz (2D): e_vec = (v x h)/GM - r_hat
    ex = vel[:, 1] * h / GM - pos[:, 0] / r; ey = -vel[:, 0] * h / GM - pos[:, 1] / r
    return E, h, np.arctan2(ey, ex)

def t_orbit(m, M):
    T = {}
    def run(v0, tend, dt):
        (t, p, v), secs = call(m.simulate, 120, (1.0, 0.0), v0, 1.0, tend, dt)
        return np.asarray(t, float), np.asarray(p, float), np.asarray(v, float)
    def drift(key, v0, tend, dt):
        t, p, v = run(v0, tend, dt)
        if not np.isfinite(p).all() or not np.isfinite(v).all(): M[key + "_nan"] = True; return 9, 9, 999
        E, h, w = orbit_inv(p, v, 1.0)
        dE = float(np.abs(E / E[0] - 1).max()); dh = float(np.abs(h / h[0] - 1).max())
        dw = float(abs(math.degrees(math.atan2(math.sin(w[-1] - w[0]), math.cos(w[-1] - w[0])))))
        M[key + "_energy_drift_pct"] = round(100 * dE, 4); M[key + "_angmom_drift_pct"] = round(100 * dh, 4); M[key + "_precession_deg"] = round(dw, 3)
        return dE, dh, dw
    def o1():  # e = 0.44, period ~14.99, 100 orbits
        dE, dh, dw = drift("orb_e044", (0.0, 1.2), 1500.0, 0.05); return dE < 0.01 and dh < 0.01
    def o2():
        dE, dh, dw = drift("orb_e044", (0.0, 1.2), 1500.0, 0.05); return dw < 2.0
    def o3():  # e ~ 0.91: close periapsis pass (r_p ~ 0.047), ~21 orbits
        dE, dh, dw = drift("orb_e091", (0.0, 0.3), 50.0, 0.01); return dE < 0.01 and dh < 0.01 and dw < 2.0
    def o4():
        t, p, v = run((0.0, 1.0), 2.0, 0.1)
        return len(t) == 21 and p.shape == (21, 2) and v.shape == (21, 2) and abs(t[-1] - 2) < 1e-6 and np.allclose(p[0], [1, 0])
    T["O1_energy_100_orbits"] = o1; T["O2_no_precession"] = o2; T["O3_eccentric_close_pass"] = o3; T["O4_output_format"] = o4
    return T

# ---------------- bounce ----------------
def t_bounce(m, M):
    T = {}
    def run(h0, e, tend, dt=0.001):
        (t, y), secs = call(m.simulate, 120, h0, e, tend, dt)
        return np.asarray(t, float), np.asarray(y, float)
    def peaks_ok(h0, e, key):
        t, y = run(h0, e, 6.0); t1 = math.sqrt(2 * h0 / G); errs = []
        imp = t1
        for k in range(1, 6):
            tk = e ** k * t1; peak_t = imp + tk; w = (t > peak_t - tk / 2) & (t < peak_t + tk / 2)
            got = y[w].max() if w.any() else float("nan"); exp = h0 * e ** (2 * k)
            errs.append(100 * (got / exp - 1)); imp += 2 * tk
        M[key + "_peak_err_pct"] = [round(x, 2) for x in errs]
        return all(abs(x) < 2 for x in errs)
    def b1(): return peaks_ok(1.0, 0.8, "b08") and peaks_ok(2.0, 0.5, "b05")
    def b2():
        t, y = run(1.0, 0.8, 6.0); d = np.diff(y); i = int(np.argmax((d[:-1] < 0) & (d[1:] >= 0))) + 1; t_imp = t[i]; M["first_impact_s"] = round(float(t_imp), 4)
        return abs(t_imp - math.sqrt(2 / G)) < 0.005
    def b3():
        t, y = run(1.0, 0.8, 6.0); M["min_y_mm"] = round(1000 * float(y.min()), 3); return y.min() > -1e-3
    def b4():
        t, y = run(1.0, 0.8, 6.0); tstop = math.sqrt(2 / G) * 1.8 / 0.2
        late = y[t > tstop + 0.3]; M["rest_max_y_mm"] = round(1000 * float(np.abs(late).max()), 3); M["t_stop_exact"] = round(tstop, 3)
        return np.isfinite(late).all() and np.abs(late).max() < 1e-3
    def b5():
        t, y = run(1.0, 0.8, 2.0, 0.01)
        return len(t) == len(y) == 201 and abs(t[-1] - 2) < 1e-6 and abs(y[0] - 1) < 1e-9
    T["B1_bounce_heights"] = b1; T["B2_impact_time"] = b2; T["B3_never_below_floor"] = b3; T["B4_comes_to_rest"] = b4; T["B5_output_format"] = b5
    return T

# ---------------- scarf ----------------
def t_scarf(m, M):
    T = {}; cache = {}
    def run(wind):
        if wind not in cache:
            try:
                P, secs = call(m.simulate, 240, 4.0, wind, 30)
                cache[wind] = (np.asarray(P, float), secs); M[f"scarf_w{wind:g}_secs"] = round(secs, 1)
            except Timeout:
                M[f"scarf_w{wind:g}_secs"] = ">240"; cache[wind] = (None, 240)
        return cache[wind][0]
    def edges(P):
        a = np.linalg.norm(np.diff(P, axis=1), axis=-1); b = np.linalg.norm(np.diff(P, axis=2), axis=-1)
        return a, b
    def s1():
        ok = True
        for w in (5.0, 0.0):
            P = run(w); ok &= P is not None and P.shape == (121, 144, 52, 3) and bool(np.isfinite(P).all())
        if ok:
            P = run(5.0); i0 = np.stack(np.meshgrid(np.arange(144), np.arange(52), indexing="ij"), -1)
            ok &= np.allclose(P[0, :, :, 1], 0.01 * i0[..., 1], atol=1e-6) and np.allclose(P[0, :, :, 2], -0.01 * i0[..., 0], atol=1e-6)
        return bool(ok)
    def s2():
        ok = True
        for w in (5.0, 0.0):
            P = run(w)
            if P is None or not np.isfinite(P).all(): return False
            d = np.linalg.norm(P[:, 0] - P[0:1, 0], axis=-1).max(); M[f"pin_move_mm_w{w:g}"] = round(1000 * float(d), 3); ok &= d < 1e-3
        return bool(ok)
    def s3():
        ok = True
        for w in (5.0, 0.0):
            P = run(w)
            if P is None or not np.isfinite(P).all(): return False
            a, b = edges(P[1:]); s = max(a.max(), b.max()) / 0.01 - 1
            M[f"max_stretch_pct_w{w:g}"] = round(100 * float(s), 2)
            M[f"mean_stretch_pct_final_w{w:g}"] = round(100 * float((a[-1].mean() / 0.01 - 1)), 2)
            ok &= s <= 0.10
        return bool(ok)
    def s4():
        P = run(0.0)
        if P is None or not np.isfinite(P).all(): return False
        mx = float(np.abs(P[-1, :, :, 0]).mean()); zb = float(P[-1, -1, :, 2].mean())
        M["nowind_mean_abs_x_cm"] = round(100 * mx, 2); M["nowind_bottom_z_m"] = round(zb, 4)
        return mx < 0.01 and -1.43 * 1.10 <= zb <= -1.43 * 0.97
    def s5():
        P = run(5.0)
        if P is None or not np.isfinite(P).all(): return False
        mx = float(P[-1, :, :, 0].mean()); M["wind_final_mean_x_cm"] = round(100 * mx, 2)
        M["wind_bottom_mean_x_cm"] = round(100 * float(P[-1, -1, :, 0].mean()), 2)
        return mx > 0.05
    def s6():
        ok = True
        for w in (5.0, 0.0):
            P = run(w)
            if P is None or not np.isfinite(P).all(): return False
            v = np.linalg.norm(np.diff(P, axis=0), axis=-1).max() * 30; M[f"max_speed_ms_w{w:g}"] = round(float(v), 2); ok &= v < 30
        return bool(ok)
    T["S1_shape_finite_start"] = s1; T["S2_pole_fixed"] = s2; T["S3_stretch_under_10pct"] = s3; T["S4_hangs_without_wind"] = s4
    T["S5_wind_blows_it"] = s5; T["S6_no_explosion"] = s6
    return T

SUITES = dict(pendulum=t_pendulum, orbit=t_orbit, bounce=t_bounce, scarf=t_scarf)

class _Dummy: pass

if __name__ == "__main__":
    task, path = sys.argv[1], sys.argv[2]; M = {}
    try:
        m = load(path)
    except Exception as e:
        print(json.dumps(dict(passed=0, fails=["import"], error="import: " + repr(e)[:300], metrics=M))); sys.exit()
    tests = SUITES[task](m, M); passed, fails, errs = 0, [], {}
    for k, f in tests.items():
        try:
            ok = bool(f())
        except Timeout:
            ok = False; errs[k] = "timeout"
        except Exception as e:
            ok = False; errs[k] = repr(e)[:200]
        passed += ok
        if not ok: fails.append(k)
    print(json.dumps(dict(passed=passed, fails=fails, errors=errs, metrics=M)))
