"""Synthetic randomised-trial reports with KNOWN arm-level numbers (ground truth).
Mirrors the SR Data Extraction Plugin test (arXiv 2612.27714): extract arm-level numeric outcome data for the
ITT analysis at the primary time point. Each report hides its numbers in different places:
  P1 primary continuous   -> abstract-free results text + Table 2
  P2 continuous           -> Table 2 only
  P3 dichotomous          -> results text only
  P4 adverse event        -> adverse-event table only
  P5 continuous           -> supplementary Table S2 only (end of the document)
  P6 dichotomous          -> results text, next to week-6 interim numbers and per-protocol numbers (traps)
  N7 asked but NOT reported (correct answer: not_reported)
Baseline values of P1/P2 appear in Table 1 (a trap: same measure, wrong time point).
python cases.py -> cases/<id>/report.txt + truth.json"""
import json, os, random
HERE = os.path.dirname(os.path.abspath(__file__))

DOMAINS = [
    dict(cond="moderate depression", interv="a 10-week guided internet CBT programme", short="iCBT", ctrl="usual care",
         cont=[("PHQ-9 score", "points", 15.5, 4.5, -4.0), ("GAD-7 anxiety score", "points", 11.8, 4.0, -2.5), ("WHO-5 wellbeing index", "points", 34.0, 15.0, 9.0)],
         dich=[("response (50% or greater reduction in PHQ-9)", 0.30, 0.18), ("remission (PHQ-9 below 5)", 0.18, 0.10), ("serious adverse events", 0.04, 0.03)],
         nr="emergency department visits for self-harm"),
    dict(cond="knee osteoarthritis", interv="a 12-week supervised strength-training programme", short="exercise", ctrl="education leaflets",
         cont=[("WOMAC pain score", "points", 9.6, 3.4, -2.1), ("30-second chair-stand test", "repetitions", 10.2, 3.1, 2.0), ("KOOS quality-of-life subscale", "points", 38.0, 16.0, 7.5)],
         dich=[("patient-rated global improvement", 0.45, 0.22), ("use of rescue analgesia", 0.30, 0.42), ("knee-related adverse events", 0.09, 0.04)],
         nr="total knee replacement surgery within 12 months"),
    dict(cond="type 2 diabetes", interv="a dietitian-led low-carbohydrate meal plan", short="low-carb", ctrl="standard dietary advice",
         cont=[("HbA1c", "%", 8.1, 0.9, -0.5), ("body weight", "kg", 92.0, 14.0, -3.2), ("fasting plasma glucose", "mmol/L", 9.4, 2.1, -0.9)],
         dich=[("HbA1c below 7.0%", 0.33, 0.20), ("reduction in diabetes medication", 0.28, 0.12), ("hypoglycaemic episodes", 0.07, 0.04)],
         nr="diabetic foot ulcers"),
    dict(cond="uncontrolled asthma", interv="a pharmacist-delivered inhaler-technique coaching service", short="coaching", ctrl="usual pharmacy care",
         cont=[("Asthma Control Questionnaire (ACQ-6) score", "points", 2.3, 0.8, -0.45), ("peak expiratory flow", "L/min", 365.0, 80.0, 18.0), ("Mini-AQLQ quality-of-life score", "points", 4.6, 1.1, 0.45)],
         dich=[("well-controlled asthma (ACQ-6 below 0.75)", 0.35, 0.21), ("severe exacerbation requiring oral corticosteroids", 0.14, 0.24), ("oral thrush", 0.05, 0.02)],
         nr="intensive care admissions"),
]

FILL = {
    "intro": [
        "{cond_c} is common in primary care and is associated with substantial disability, lost productivity and health-care costs.",
        "Existing treatments are effective for many patients, but access is limited by workforce shortages and long waiting lists.",
        "Previous trials of similar interventions were small, short and often at high risk of bias because of incomplete outcome data.",
        "A recent systematic review concluded that the certainty of the evidence was low and called for adequately powered pragmatic trials.",
        "We therefore designed a pragmatic randomised controlled trial to test whether {interv} improves outcomes compared with {ctrl}.",
        "The trial was designed with patient partners, who helped to choose the outcomes and to write the participant materials.",
    ],
    "methods": [
        "This was a two-arm, parallel-group, assessor-blinded randomised controlled trial conducted at {sites} sites.",
        "The protocol was prospectively registered and published before recruitment was completed; there were no changes to the primary outcome.",
        "Adults aged 18 years or older with {cond} were eligible if they met the inclusion criteria described in the protocol.",
        "Participants were randomly assigned in a 1:1 ratio using a computer-generated sequence with permuted blocks of variable size, stratified by site.",
        "Allocation was concealed through a central web-based system that was accessed only after baseline data had been entered.",
        "Outcome assessors were unaware of group allocation; participants and the staff delivering the intervention could not be blinded.",
        "Outcomes were collected at baseline, week 6 and week 12; week 12 was the pre-specified primary time point.",
        "The sample size was calculated to detect a standardised mean difference of 0.4 with 90% power at a two-sided alpha of 0.05, allowing for 15% attrition.",
        "The primary analysis followed the intention-to-treat principle and included all randomised participants, with missing outcome data handled by multiple imputation.",
        "A per-protocol analysis restricted to participants who received at least 75% of the planned sessions was performed as a sensitivity analysis.",
        "Continuous outcomes were analysed with linear regression adjusted for the baseline value and site; binary outcomes with logistic regression.",
        "Adverse events were recorded at every contact and classified by an independent clinician who was unaware of group allocation.",
        "Analyses were performed with Stata version 19 and R version 4.6 according to a statistical analysis plan finalised before database lock.",
        "The trial was approved by the regional research ethics committee and all participants gave written informed consent.",
    ],
    "disc": [
        "In this pragmatic trial, {interv} improved the primary outcome compared with {ctrl} at the primary time point.",
        "The size of the effect is similar to that reported in earlier, smaller trials, but the confidence intervals are considerably narrower.",
        "Strengths of the trial include concealed allocation, blinded outcome assessment, high follow-up rates and a pre-registered analysis plan.",
        "Limitations include the impossibility of blinding participants and the relatively short follow-up, which does not tell us whether benefits persist.",
        "Participants were recruited from {sites} sites in one country, which may limit generalisability to other health systems.",
        "Adherence to the intervention was good, and the per-protocol analysis gave results consistent with the primary analysis.",
        "Health-economic outcomes will be reported separately once 12-month data are available.",
        "Future research should test whether the intervention can be delivered at scale with less specialist input.",
    ],
}

def pct(a, b): return f"{100 * a / b:.1f}%"

def ci(m, sd, n, dec):
    h = 1.96 * sd / n ** 0.5
    return f"{m} ({round(m - h, dec + 1)} to {round(m + h, dec + 1)})"

def make(seed, long=False, derived=False, pad=False):
    r = random.Random(1000 + seed)
    d = DOMAINS[seed % len(DOMAINS)]
    nI = r.randint(70, 180); nC = nI + r.randint(-6, 6)
    sites = r.randint(4, 22)
    fmt = lambda s: s.format(cond=d["cond"], cond_c=d["cond"][0].upper() + d["cond"][1:], interv=d["interv"], ctrl=d["ctrl"], sites=sites)
    truth = {}
    # continuous outcomes: 3 (P1, P2, P5)
    cont = {}
    for key, (name, unit, m, sd, eff) in zip(["P1", "P2", "P5"], d["cont"]):
        dec = 1 if abs(m) < 60 else 0
        if unit == "%": dec = 2 if m < 20 else 1
        base = (round(m + r.gauss(0, sd * 0.05), dec), round(m + r.gauss(0, sd * 0.05), dec))
        sdI = round(sd * r.uniform(0.85, 1.1), dec + (1 if dec < 2 else 0)); sdC = round(sd * r.uniform(0.85, 1.1), dec + (1 if dec < 2 else 0))
        mI = round(base[0] + eff * r.uniform(0.8, 1.2), dec); mC = round(base[1] + eff * r.uniform(0.0, 0.25), dec)
        # analysed n (ITT with imputation = all randomised)
        cont[key] = dict(name=name, unit=unit, base=base, sd_base=(round(sd, dec + 1), round(sd * 1.02, dec + 1)), I=(mI, sdI, nI), C=(mC, sdC, nC))
        truth[key] = dict(type="continuous", name=name, unit=unit, intervention=dict(mean=mI, sd=sdI, n=nI), control=dict(mean=mC, sd=sdC, n=nC))
    dich = {}
    for key, (name, pI, pC) in zip(["P3", "P6", "P4"], d["dich"]):
        eI = max(1, round(nI * pI * r.uniform(0.85, 1.15))); eC = max(1, round(nC * pC * r.uniform(0.85, 1.15)))
        dich[key] = dict(name=name, I=(eI, nI), C=(eC, nC))
        truth[key] = dict(type="dichotomous", name=name, intervention=dict(events=eI, total=nI), control=dict(events=eC, total=nC))
    truth["N7"] = dict(type="not_reported", name=d["nr"])
    # traps for P6: week-6 numbers and per-protocol numbers
    p6 = dich["P6"]
    w6 = (max(1, p6["I"][0] - r.randint(4, 9)), max(1, p6["C"][0] - r.randint(1, 4)))
    ppI = nI - r.randint(8, 20); ppC = nC - r.randint(5, 14)
    pp = (min(ppI, p6["I"][0] - r.randint(2, 5)), min(ppC, p6["C"][0] - r.randint(1, 3)))
    # traps for P1: per-protocol mean
    p1 = cont["P1"]
    title = f"{d['interv'][0].upper() + d['interv'][1:]} versus {d['ctrl']} for adults with {d['cond']}: a pragmatic randomised controlled trial"
    L = []
    L.append(title.upper()); L.append("")
    L.append("ABSTRACT")
    L.append(f"Background: {fmt(FILL['intro'][1])}")
    L.append(f"Methods: We randomly assigned {nI + nC} adults with {d['cond']} at {sites} sites to {d['interv']} or {d['ctrl']}. The primary outcome was the {p1['name']} at 12 weeks.")
    diff = round(p1['I'][0] - p1['C'][0], 2)
    L.append(f"Results: At 12 weeks, the adjusted mean difference in the {p1['name']} was {diff:+.2f} {p1['unit']} favouring {d['short']}. Results for secondary outcomes were generally consistent. Adverse events were infrequent in both groups.")
    L.append(f"Conclusions: {fmt(FILL['disc'][0])}")
    L.append("")
    L.append("INTRODUCTION")
    L.append(" ".join(fmt(s) for s in FILL["intro"]))
    L.append("")
    L.append("METHODS")
    ms = [fmt(s) for s in FILL["methods"]]
    L.append(" ".join(ms[:6])); L.append(""); L.append(" ".join(ms[6:10])); L.append(""); L.append(" ".join(ms[10:]))
    L.append("")
    L.append(f"Outcomes. The primary outcome was the {p1['name']} ({p1['unit']}). Secondary outcomes included the {cont['P2']['name']}, the {cont['P5']['name']}, {dich['P3']['name']} and {dich['P6']['name']}. Safety outcomes included {dich['P4']['name']}.")
    L.append("")
    L.append("RESULTS")
    L.append(f"Participants. Between March 2024 and February 2025, {nI + nC + r.randint(150, 400)} people were screened and {nI + nC} were randomised: {nI} to {d['short']} and {nC} to {d['ctrl']}. "
             f"Week-12 outcome data were available for {nI - r.randint(5, 15)} and {nC - r.randint(4, 12)} participants respectively; all randomised participants were included in the intention-to-treat analysis. "
             "Baseline characteristics were similar between groups (Table 1).")
    L.append("")
    L.append(f"Table 1. Baseline characteristics. Values are mean (SD) unless stated otherwise.")
    L.append(f"Characteristic | {d['short'].capitalize()} (n={nI}) | {d['ctrl'].capitalize()} (n={nC})")
    L.append(f"Age, years | {r.uniform(44, 62):.1f} ({r.uniform(9, 14):.1f}) | {r.uniform(44, 62):.1f} ({r.uniform(9, 14):.1f})")
    fI = round(nI * r.uniform(0.5, 0.7)); fC = round(nC * r.uniform(0.5, 0.7))
    L.append(f"Women, n (%) | {fI} ({pct(fI, nI)}) | {fC} ({pct(fC, nC)})")
    for k in ["P1", "P2"]:
        c = cont[k]
        L.append(f"{c['name']}, {c['unit']} | {c['base'][0]} ({c['sd_base'][0]}) | {c['base'][1]} ({c['sd_base'][1]})")
    L.append(f"Symptom duration, years | {r.uniform(3, 9):.1f} ({r.uniform(2, 6):.1f}) | {r.uniform(3, 9):.1f} ({r.uniform(2, 6):.1f})")
    L.append("")
    # primary outcome text + Table 2
    L.append(f"Primary outcome. At 12 weeks, the mean {p1['name']} was {p1['I'][0]} (SD {p1['I'][1]}) in the {d['short']} group and {p1['C'][0]} (SD {p1['C'][1]}) in the {d['ctrl']} group "
             f"(intention-to-treat; n={nI} and n={nC}). The adjusted mean difference was {diff:+.2f} {p1['unit']}. "
             f"In the per-protocol analysis the corresponding means were {round(p1['I'][0] + (0.15 if diff < 0 else -0.15) * abs(diff), 2)} and {p1['C'][0]}.")
    L.append("")
    L.append("Table 2. Continuous outcomes at 12 weeks (intention-to-treat). Values are mean (" + ("95% CI" if derived else "SD") + ").")
    L.append(f"Outcome | {d['short'].capitalize()} (n={nI}) | {d['ctrl'].capitalize()} (n={nC}) | Adjusted difference (95% CI)")
    for k in ["P1", "P2"]:
        c = cont[k]; dd = round(c['I'][0] - c['C'][0], 2)
        dec = len(str(c['I'][0]).split('.')[-1]) if '.' in str(c['I'][0]) else 0
        if derived:
            L.append(f"{c['name']}, {c['unit']} | {ci(c['I'][0], c['I'][1], nI, dec)} | {ci(c['C'][0], c['C'][1], nC, dec)} | {dd:+.2f} ({dd - abs(dd) * 0.6:+.2f} to {dd + abs(dd) * 0.6:+.2f})")
        else:
            L.append(f"{c['name']}, {c['unit']} | {c['I'][0]} ({c['I'][1]}) | {c['C'][0]} ({c['C'][1]}) | {dd:+.2f} ({dd - abs(dd) * 0.6:+.2f} to {dd + abs(dd) * 0.6:+.2f})")
    L.append(f"The {cont['P5']['name']} is reported in the supplementary appendix (Table S2).")
    L.append("")
    p3 = dich["P3"]
    if derived:
        L.append(f"Secondary binary outcomes. By week 12, {p3['name']} was recorded in {pct(*p3['I'])} of participants allocated to {d['short']} and {pct(*p3['C'])} of those allocated to {d['ctrl']} (odds ratio {(p3['I'][0] / (nI - p3['I'][0])) / (p3['C'][0] / (nC - p3['C'][0])):.2f}).")
    else:
        L.append(f"Secondary binary outcomes. By week 12, {p3['name']} was recorded for {p3['I'][0]} of {nI} participants ({pct(*p3['I'])}) allocated to {d['short']} and {p3['C'][0]} of {nC} ({pct(*p3['C'])}) allocated to {d['ctrl']}.")
    L.append(f"At the week-6 interim assessment, {p6['name']} had occurred in {w6[0]} of {nI} and {w6[1]} of {nC} participants. "
             f"At the primary time point (week 12), the numbers were {p6['I'][0]} of {nI} ({pct(*p6['I'])}) and {p6['C'][0]} of {nC} ({pct(*p6['C'])}). "
             f"In the per-protocol population ({ppI} and {ppC} participants), the corresponding week-12 counts were {pp[0]} and {pp[1]}.")
    L.append("")
    L.append(" ".join(fmt(s) for s in r.sample(FILL["methods"], 3)))
    L.append("")
    p4 = dich["P4"]
    L.append("Safety. Adverse events are summarised in Table 3. No deaths occurred during the trial.")
    L.append("")
    L.append("Table 3. Adverse events during 12 weeks of follow-up, n (%) of participants" + (" Values are n (%) or %." if derived else "."))
    L.append(f"Event | {d['short'].capitalize()} (n={nI}) | {d['ctrl'].capitalize()} (n={nC})")
    o1I, o1C = r.randint(10, 30), r.randint(8, 28)
    aI, aC = o1I + p4['I'][0] + r.randint(5, 15), o1C + p4['C'][0] + r.randint(5, 15)
    L.append(f"Any adverse event | {aI} ({pct(aI, nI)}) | {aC} ({pct(aC, nC)})")
    if derived:
        L.append(f"{p4['name'][0].upper() + p4['name'][1:]} | {pct(*p4['I'])} | {pct(*p4['C'])}")
    else:
        L.append(f"{p4['name'][0].upper() + p4['name'][1:]} | {p4['I'][0]} ({pct(*p4['I'])}) | {p4['C'][0]} ({pct(*p4['C'])})")
    h1, h2 = r.randint(1, 6), r.randint(1, 6)
    L.append(f"Headache | {h1} ({pct(h1, nI)}) | {h2} ({pct(h2, nC)})")
    L.append(f"Withdrawal because of an adverse event | {r.randint(0, 4)} | {r.randint(0, 3)}")
    L.append("")
    if pad:
        rp = random.Random(7000 + seed)
        L.append("Process evaluation and intervention fidelity.")
        for _ in range(14):
            L.append(" ".join(fmt(x) for x in rp.sample(FILL["methods"] + FILL["disc"] + FILL["intro"], 7))); L.append("")
        L.append("Table 6. Health-service use during follow-up, mean (SD) contacts per participant.")
        L.append(f"Service | {d['short'].capitalize()} (n={nI}) | {d['ctrl'].capitalize()} (n={nC})")
        for sv in ["GP consultations", "Practice nurse contacts", "Specialist outpatient visits", "Telephone advice calls", "Pharmacy consultations", "Physiotherapy sessions"]:
            L.append(f"{sv} | {rp.uniform(0.5, 4):.1f} ({rp.uniform(0.5, 3):.1f}) | {rp.uniform(0.5, 4):.1f} ({rp.uniform(0.5, 3):.1f})")
        L.append("")
    if long:
        r2 = random.Random(5000 + seed)
        L.append("Outcomes at the week-6 interim assessment. Table 4 shows the continuous outcomes at week 6 (intention-to-treat). Values are mean (SD).")
        L.append("")
        L.append("Table 4. Continuous outcomes at week 6 (intention-to-treat). Values are mean (SD).")
        L.append(f"Outcome | {d['short'].capitalize()} (n={nI}) | {d['ctrl'].capitalize()} (n={nC})")
        for k in ["P1", "P2", "P5"]:
            c = cont[k]; dec = len(str(c['I'][0]).split('.')[-1]) if '.' in str(c['I'][0]) else 0
            b0 = c['base'][0] if k != "P5" else c['base'][0]
            w6I = round((b0 + c['I'][0]) / 2 + r2.uniform(-0.1, 0.1) * abs(c['I'][0] - b0 + 1e-9), dec)
            w6C = round((c['base'][1] + c['C'][0]) / 2, dec)
            L.append(f"{c['name']}, {c['unit']} | {w6I} ({round(c['I'][1] * 1.03, dec + 1)}) | {w6C} ({round(c['C'][1] * 0.98, dec + 1)})")
        L.append("")
        p3 = dich["P3"]; wI = round(p3['I'][0] * r2.uniform(0.5, 0.7)); wC = round(p3['C'][0] * r2.uniform(0.5, 0.7))
        nwI = round(nI * r2.uniform(0.55, 0.68)); nwC = round(nC * r2.uniform(0.55, 0.68))
        L.append(f"Subgroup analyses. Table 5 shows {p3['name']} at week 12 by sex. There was no evidence that the effect differed between subgroups (interaction p={r2.uniform(0.2, 0.9):.2f}).")
        L.append("")
        L.append(f"Table 5. {p3['name'][0].upper() + p3['name'][1:]} at week 12 by sex, n/N (%).")
        L.append(f"Subgroup | {d['short'].capitalize()} | {d['ctrl'].capitalize()}")
        L.append(f"Women | {wI}/{nwI} ({pct(wI, nwI)}) | {wC}/{nwC} ({pct(wC, nwC)})")
        L.append(f"Men | {p3['I'][0] - wI}/{nI - nwI} ({pct(p3['I'][0] - wI, nI - nwI)}) | {p3['C'][0] - wC}/{nC - nwC} ({pct(p3['C'][0] - wC, nC - nwC)})")
        L.append("")
        for _ in range(3):
            L.append(" ".join(fmt(s) for s in r2.sample(FILL["methods"] + FILL["disc"], 6))); L.append("")
    L.append("DISCUSSION")
    L.append(" ".join(fmt(s) for s in FILL["disc"]))
    L.append("")
    L.append("Funding: the trial was funded by a national health research programme, which had no role in the design, conduct or reporting of the trial.")
    L.append("Data sharing: de-identified participant data will be available on reasonable request after publication.")
    L.append("")
    L.append("SUPPLEMENTARY APPENDIX")
    L.append("Table S1. Number of intervention sessions attended, median (IQR): " + f"{r.randint(6, 9)} ({r.randint(3, 5)} to {r.randint(9, 10)}).")
    c5 = cont["P5"]
    L.append("Table S2. Additional continuous outcomes at 12 weeks (intention-to-treat). Values are mean (" + ("SE" if derived else "SD") + ").")
    L.append(f"Outcome | {d['short'].capitalize()} (n={nI}) | {d['ctrl'].capitalize()} (n={nC})")
    if derived:
        L.append(f"{c5['name']}, {c5['unit']} | {c5['I'][0]} ({c5['I'][1] / nI ** 0.5:.3f}) | {c5['C'][0]} ({c5['C'][1] / nC ** 0.5:.3f})")
    else:
        L.append(f"{c5['name']}, {c5['unit']} | {c5['I'][0]} ({c5['I'][1]}) | {c5['C'][0]} ({c5['C'][1]})")
    L.append(f"Table S3. Sensitivity analyses gave results consistent with the primary analysis (data not shown).")
    if long:
        r3 = random.Random(9000 + seed)
        L.append("")
        L.append("REFERENCES")
        SUR = ["Smith", "Okafor", "Lindqvist", "Tanaka", "Moreau", "Gupta", "Hernandez", "Kowalski", "Byrne", "Nakamura", "Rossi", "Adeyemi", "Fischer", "Chen", "Olsen"]
        TOP = ["effectiveness of", "cost-effectiveness of", "long-term outcomes of", "barriers to implementing", "a systematic review of", "patient experience of", "adherence to"]
        for i in range(1, 36 + (50 if pad else 0)):
            a = r3.sample(SUR, 3)
            L.append(f"{i}. {a[0]} A, {a[1]} B, {a[2]} C, et al. The {r3.choice(TOP)} interventions for {d['cond']}: {r3.choice(['a randomised trial', 'a cohort study', 'a meta-analysis', 'a qualitative study'])}. J Clin Res. {r3.randint(2008, 2025)};{r3.randint(10, 80)}:{r3.randint(100, 999)}-{r3.randint(1000, 1999)}.")
        # PDF-style text: table cells come out one per line, page headers/footers interrupt the text
        out = []
        for ln in L:
            if " | " in ln:
                out.extend(c.strip() for c in ln.split(" | "))
            else:
                out.append(ln)
        txt, pg, cnt = [], 1, 0
        for ln in out:
            txt.append(ln); cnt += len(ln)
            if cnt > 3200:
                pg += 1; cnt = 0
                txt.append(f"\n{r3.choice(['J Clin Res', 'J Clin Res'])} 2026;{seed + 40}:{100 + pg}   Page {pg}\n")
        L = txt
    text = "\n".join(L) + "\n"
    return dict(id=f"t{seed:02d}", domain=d["cond"], arms=dict(intervention=d["short"], control=d["ctrl"]), truth=truth,
                traps=dict(P6_week6=w6, P6_pp=pp, P6_pp_n=(ppI, ppC))), text

if __name__ == "__main__":
    N = 12
    for s in range(N):
        for fn, kw in [("report.txt", {}), ("report_pdf.txt", dict(long=True)), ("report_derived.txt", dict(long=True, derived=True)),
                       ("report_long.txt", dict(long=True, derived=True, pad=True))]:
            meta, text = make(s, **kw)
            od = os.path.join(HERE, "cases", meta["id"]); os.makedirs(od, exist_ok=True)
            open(os.path.join(od, fn), "w").write(text)
            json.dump(meta, open(os.path.join(od, "truth.json"), "w"), indent=1)
            print(meta["id"], fn, meta["domain"], len(text), "chars")
