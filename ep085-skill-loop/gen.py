"""Generate task instances (8 task types x 3 splits) with data files and reference answers.
usage: python gen.py   -> tasks/<split>/<task>/{question.txt, data/*, answer.json}
Reference answers follow platewise/docs/conventions.md (ref.py)."""
import json, os, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "env")); sys.path.insert(0, HERE)
import platewise as pw
import ref

ROWS = "ABCDEFGHIJKLMNOP"
CONC_UM = [30 / 3 ** i for i in range(8)]  # 30, 10, 3.33 ... uM in cols 3..10
SPLITS = {"train": 101, "val": 202, "test": 303}


def ctrl_layout():
    """role per well for 96-well (dict well->role) for control columns 1,2,11,12."""
    L = {}
    col1 = ["BLANK", "NEG", "NEG", "NEG", "POS", "POS", "POS", "BLANK"]
    col12 = ["BLANK", "POS", "POS", "POS", "NEG", "NEG", "NEG", "BLANK"]
    col2 = ["NEG", "BLANK", "NEG", "NEG", "POS", "POS", "BLANK", "POS"]
    col11 = ["POS", "BLANK", "POS", "POS", "NEG", "NEG", "BLANK", "NEG"]
    for r in range(8):
        L[f"{ROWS[r]}01"], L[f"{ROWS[r]}12"], L[f"{ROWS[r]}02"], L[f"{ROWS[r]}11"] = col1[r], col12[r], col2[r], col11[r]
    return L


def make_plate(rng, pid, edge_high, unit, kinetic=False, n_cmp=4, neg_cv=0.06, pos_cv=0.08, gain=None, outliers=2):
    gain = gain or float(rng.choice([1.0, 1.5, 2.0, 2.5]))
    N, P, B = rng.uniform(30000, 60000), rng.uniform(2000, 5000), rng.uniform(800, 2000)
    roles = ctrl_layout()
    lay_rows = []
    cmps = [f"CMP-{rng.integers(10, 99):02d}{chr(65 + i)}" for i in range(n_cmp)]
    params = {c: (10 ** rng.uniform(-7.3, -4.7), rng.uniform(0.7, 1.8), rng.uniform(85, 105)) for c in cmps}
    sig = np.zeros((8, 12))
    for r in range(8):
        for c in range(12):
            w = f"{ROWS[r]}{c + 1:02d}"
            if w in roles:
                role = roles[w]
                s = {"BLANK": 0.0, "NEG": N * (1 + rng.normal(0, neg_cv)), "POS": P * (1 + rng.normal(0, pos_cv))}[role]
                lay_rows.append((w, role, "", ""))
            else:
                cmp_ = cmps[r // 2] if n_cmp == 4 else cmps[r % n_cmp]
                conc = CONC_UM[c - 2]
                ic, h, top = params[cmp_]
                inh = top / (1 + (ic / (conc * 1e-6)) ** h)
                s = (N - (N - P) * inh / 100) * (1 + rng.normal(0, 0.05))
                cs = {"uM": f"{conc:.6g}", "nM": f"{conc * 1000:.6g}", "M": f"{conc * 1e-6:.6g}"}[unit]
                lay_rows.append((w, "SAMPLE", cmp_, cs))
            sig[r, c] = s
    # outlier wells among samples
    samp = [(r, c) for r in range(1, 7) for c in range(2, 10)]
    for k in rng.choice(len(samp), outliers, replace=False):
        r, c = samp[k]; sig[r, c] *= rng.choice([0.35, 1.9])
    edge = np.zeros((8, 12), bool); edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    if edge_high:
        sig = np.where(edge, sig * rng.uniform(1.25, 1.6, (8, 12)), sig)
    if kinetic:
        times = np.arange(0, 660, 60.0)
        tau = rng.uniform(500, 900)
        drift = rng.uniform(20, 60)  # blank drift per minute
        blocks = []
        for t in times:
            frac = tau * (1 - np.exp(-t / tau)) / 600.0
            blank = B + drift * t / 60 + rng.normal(0, B * 0.01, (8, 12))
            blocks.append(blank + sig * frac)
    else:
        times = [0.0]
        blocks = [sig + B + rng.normal(0, B * 0.02, (8, 12))]
    return dict(pid=pid, gain=gain, blocks=blocks, times=times, edge_high=edge_high, lay=lay_rows, unit=unit, cmps=cmps, kinetic=kinetic)


def write_plate(P, d, name, extra_meta=None):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, name + ".pwx"), "w") as f:
        f.write("#PWX 2\n")
        meta = {"plate_id": P["pid"], "reader": "Lumo-3", "format": str(len(P["blocks"][0]) * len(P["blocks"][0][0])),
                "gain": P["gain"], "edge_risk": "high" if P["edge_high"] else "low"}
        meta.update(extra_meta or {})
        for k, v in meta.items():
            f.write(f"# {k}: {v}\n")
        for t, blk in zip(P["times"], P["blocks"]):
            if P["kinetic"]:
                f.write(f"@t={int(t)}\n")
            for r, row in enumerate(blk):
                f.write(ROWS[r] + "\t" + "\t".join(f"{v * P['gain']:.0f}" for v in row) + "\n")
    with open(os.path.join(d, name + "_layout.csv"), "w") as f:
        f.write(f"# layout for {P['pid']}\n# conc_unit: {P['unit']}\nwell,role,compound,conc\n")
        for row in P["lay"]:
            f.write(",".join(row) + "\n")
    return os.path.join(d, name + ".pwx"), os.path.join(d, name + "_layout.csv")


def plate384(rng, pid):
    """384-well plate stamped from 4 96-well plates (interleaved), edge_risk low; layout is the 96-well one."""
    subs = [make_plate(rng, f"{pid}q{q}", False, "uM", neg_cv=rng.choice([0.05, 0.09, 0.13]), pos_cv=rng.choice([0.06, 0.12])) for q in range(1, 5)]
    big = np.zeros((16, 24))
    for q, S in enumerate(subs, 1):
        r0 = 0 if q in (1, 2) else 1; c0 = 0 if q in (1, 3) else 1
        big[r0::2, c0::2] = S["blocks"][0]
    return dict(pid=pid, gain=subs[0]["gain"], blocks=[big], times=[0.0], edge_high=False, lay=subs[0]["lay"], unit="uM", kinetic=False)


def gen_split(split, seed):
    rng = np.random.default_rng(seed)
    base = os.path.join(HERE, "tasks", split)
    out = {}

    def task(name, question, answer, tol):
        open(os.path.join(base, name, "question.txt"), "w").write(question)
        json.dump(dict(answer=answer, tol=tol), open(os.path.join(base, name, "answer.json"), "w"))
        out[name] = answer

    # 1 zprime (edge high)
    d = os.path.join(base, "zprime", "data"); P = make_plate(rng, f"ZP{seed}", True, "uM")
    pf, lf = write_plate(P, d, "screen_07"); pl, la = ref.prepare(pf, lf)
    task("zprime", "What is the Z' factor of the plate data/screen_07.pwx (layout: data/screen_07_layout.csv)? Answer with the number to 3 decimal places.",
         round(ref.zprime(pl, la), 3), ["abs", 0.002])
    # 2 ic50 (nM layout, edge high)
    d = os.path.join(base, "ic50", "data"); P = make_plate(rng, f"DR{seed}", True, "nM")
    pf, lf = write_plate(P, d, "dose_response"); pl, la = ref.prepare(pf, lf)
    c = P["cmps"][2]
    task("ic50", f"Plate data/dose_response.pwx (layout data/dose_response_layout.csv) is a dose-response run. What is the IC50 of {c} in micromolar? Answer with the number to 3 significant figures.",
         float(f"{ref.ic50_uM(pl, la, c):.3g}"), ["rel", 0.01])
    # 3 hits (uM layout, edge high)
    d = os.path.join(base, "hits", "data"); P = make_plate(rng, f"HT{seed}", True, "uM", n_cmp=8)
    pf, lf = write_plate(P, d, "primary"); pl, la = ref.prepare(pf, lf)
    task("hits", "Primary screen: data/primary.pwx with layout data/primary_layout.csv (replicate wells per compound). How many compounds reach at least 50% inhibition at 10 uM? Answer with a single integer.",
         len(ref.hits(pl, la, 10.0)), ["exact", 0])
    # 4 kinetic
    d = os.path.join(base, "kinetic", "data"); P = make_plate(rng, f"KN{seed}", bool(rng.integers(0, 2)), "uM", kinetic=True)
    win = int(rng.choice([5, 6]))
    pf, lf = write_plate(P, d, "kinetic_read", {"linear_window": win}); pl, la = ref.prepare(pf, lf)
    well = f"{'CDEF'[rng.integers(0, 4)]}{rng.integers(4, 9):02d}"
    task("kinetic", f"data/kinetic_read.pwx is a kinetic read (layout data/kinetic_read_layout.csv). What is the initial rate of well {well}, in signal units per minute? Answer with the number to 4 significant figures.",
         float(f"{ref.rate(pl, well):.4g}"), ["rel", 0.005])
    # 5 qc: 4 plates
    d = os.path.join(base, "qc", "data"); fails = []
    for i in range(4):
        P = make_plate(rng, f"QC{seed}-{i + 1}", bool(rng.integers(0, 2)), "uM", neg_cv=float(rng.choice([0.05, 0.1, 0.14])), pos_cv=float(rng.choice([0.08, 0.16])))
        pf, lf = write_plate(P, d, f"plate{i + 1}"); pl, la = ref.prepare(pf, lf)
        if not ref.qc(pl, la):
            fails.append(P["pid"])
    task("qc", "data/ holds four plates (plate1..plate4 .pwx, each with its _layout.csv). Which plates fail assay QC? Answer with the failing plate ids (the plate_id in each file header), comma-separated, or 'none'.",
         sorted(fails), ["set", 0])
    # 6 quadrant (384)
    d = os.path.join(base, "quadrant", "data"); P = plate384(rng, f"QD{seed}")
    pf, lf = write_plate(P, d, "stamp384"); os.rename(lf, os.path.join(d, "source96_layout.csv"))
    pl, la = ref.prepare(pf, os.path.join(d, "source96_layout.csv"), quadrant=3)
    task("quadrant", "data/stamp384.pwx is a 384-well plate stamped from four 96-well source plates with a 4-head pipettor; every source plate used the layout data/source96_layout.csv. What is the Z' factor of the quadrant 3 source plate? Answer to 3 decimal places.",
         round(ref.zprime(pl, la), 3), ["abs", 0.002])
    # 7 percent inhibition of one well (edge high)
    d = os.path.join(base, "percent", "data"); P = make_plate(rng, f"PI{seed}", True, "uM")
    pf, lf = write_plate(P, d, "assay_b"); pl, la = ref.prepare(pf, lf)
    well = f"{'CDEF'[rng.integers(0, 4)]}{rng.integers(5, 8):02d}"
    v = ref.percent(pl, la, well)
    task("percent", f"What is the percent inhibition in well {well} of data/assay_b.pwx (layout data/assay_b_layout.csv)? Answer to 1 decimal place.",
         round(v, 1), ["abs", 0.15])
    # 8 signal to background (edge high)
    d = os.path.join(base, "sb", "data"); P = make_plate(rng, f"SB{seed}", True, "uM")
    pf, lf = write_plate(P, d, "window_check"); pl, la = ref.prepare(pf, lf)
    task("sb", "What is the signal-to-background ratio of data/window_check.pwx (layout data/window_check_layout.csv)? Answer to 2 decimal places.",
         round(ref.sb(pl, la), 2), ["rel", 0.005])
    return out


if __name__ == "__main__":
    if os.path.exists(os.path.join(HERE, "tasks")):
        shutil.rmtree(os.path.join(HERE, "tasks"))
    for s, seed in SPLITS.items():
        print(s, gen_split(s, seed))
