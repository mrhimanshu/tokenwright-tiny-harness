"""How much do the traps move each answer? naive = no edge mask / no blank subtraction / mean controls / ddof 0."""
import sys, os, json, numpy as np
sys.path.insert(0, "env"); import platewise as pw
from platewise import stats, workflows
for split in ["train","val","test"]:
    b=f"tasks/{split}"
    pl=pw.read_plate(f"{b}/zprime/data/screen_07.pwx"); la=pw.read_layout(f"{b}/zprime/data/screen_07_layout.csv")
    a=json.load(open(f"{b}/zprime/answer.json"))["answer"]
    nm=stats.zprime(pl,la); pm=pl.mask_edges()
    def z0(p):
        P=stats._vals(p,la.wells_of("POS")); N=stats._vals(p,la.wells_of("NEG")); return 1-3*(P.std()+N.std())/abs(P.mean()-N.mean())
    print(split,"zprime",a,"nomask",round(nm,3),"ddof0 masked",round(z0(pm),3))
    pl=pw.read_plate(f"{b}/sb/data/window_check.pwx"); la=pw.read_layout(f"{b}/sb/data/window_check_layout.csv")
    a=json.load(open(f"{b}/sb/answer.json"))["answer"]; pm=pl.mask_edges()
    raw=np.median(stats._vals(pm,la.wells_of("NEG")))/np.median(stats._vals(pm,la.wells_of("POS")))
    p2=pl.subtract_blank(la); print("  sb",a,"noblank",round(raw,2),"nomask",round(stats.signal_to_background(p2,la),2))
    pl=pw.read_plate(f"{b}/qc/data/plate1.pwx")
