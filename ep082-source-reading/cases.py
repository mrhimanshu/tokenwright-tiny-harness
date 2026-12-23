"""Synthetic 'data room' cases: a credit agreement + amendment chain scattered across files.
One amendment is filed ONLY as an exhibit at the end of a long quarterly report (the Hebbia example).
A later annual report misstates one term (the filing-vs-agreement disagreement).
An unsigned draft term sheet proposes different terms (a trap). Plus unrelated distractor files.
python cases.py -> writes cases/<id>/ files + truth.json for N cases (seeded)."""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["margin", "maturity", "commitment", "max_leverage"]
NAMES = ["Harlow Fabrication", "Ostrander Foods", "Kestrel Logistics", "Brindle Medical", "Calloway Optics", "Pemberton Marine",
         "Thistle Analytics", "Vantor Plastics", "Quarry Lane Homes", "Ashby Robotics", "Merrow Textiles", "Selden Energy",
         "Gilmore Pharma", "Norcross Steel", "Wexford Retail", "Halden Aerospace"]
AGENTS = ["First Meridian Bank, N.A.", "Coastal Union Bank", "Northgate Capital Bank", "Bellmont Trust Company"]
FILLER = [
    "Each Loan Party represents that it is duly organized, validly existing and in good standing under the laws of its jurisdiction of organization and has all requisite power and authority to own its assets and carry on its business.",
    "The Borrower shall deliver to the Administrative Agent, within forty-five days after the end of each of the first three fiscal quarters, an unaudited consolidated balance sheet and related statements of operations and cash flows.",
    "No failure or delay by the Administrative Agent or any Lender in exercising any right or power hereunder shall operate as a waiver thereof, nor shall any single or partial exercise of any such right or power preclude any other exercise thereof.",
    "All notices and other communications provided for herein shall be in writing and shall be delivered by hand or overnight courier service, mailed by certified or registered mail or sent by electronic transmission.",
    "The Borrower agrees to pay all reasonable and documented out-of-pocket expenses incurred by the Administrative Agent and its Affiliates in connection with the syndication of the credit facilities provided for herein.",
    "If any provision of this Agreement is held to be invalid, illegal or unenforceable in any respect, the validity, legality and enforceability of the remaining provisions shall not in any way be affected or impaired thereby.",
    "Each Lender may, without the consent of the Borrower, sell participations to one or more banks or other entities in all or a portion of such Lender's rights and obligations under this Agreement.",
    "The Borrower will not, and will not permit any Subsidiary to, create, incur, assume or permit to exist any Lien on any property or asset now owned or hereafter acquired by it, except Permitted Liens.",
]
OPS = [
    "Net sales for the quarter increased compared with the prior-year period, driven primarily by higher volumes in our core product lines and favorable pricing, partially offset by unfavorable foreign currency translation.",
    "Gross margin decreased slightly as a result of higher freight and labor costs, which we expect to moderate over the remainder of the fiscal year as new supply agreements take effect.",
    "Selling, general and administrative expenses increased due to investments in our sales organization and information technology systems, including the continued rollout of our new enterprise resource planning platform.",
    "We believe that cash flows from operations, together with available borrowings, will be sufficient to fund our working capital, capital expenditures and debt service requirements for at least the next twelve months.",
    "Capital expenditures during the period related primarily to capacity expansion at our two largest facilities and to routine maintenance of existing equipment.",
    "We are subject to various legal proceedings arising in the ordinary course of business. Management does not expect the outcome of these matters to have a material adverse effect on our financial position.",
    "Our effective tax rate for the quarter differed from the statutory rate primarily due to state taxes, research credits and the tax effect of share-based compensation.",
    "Inventories increased from the prior year end as we built safety stock ahead of the planned consolidation of two distribution centers.",
    "Risk factors have not changed materially from those disclosed in our most recent Annual Report, other than as described elsewhere in this report.",
    "During the quarter we repurchased shares of our common stock under the program authorized by our Board of Directors; the remaining authorization is described in Part II.",
]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]

def fmt(field, v):
    if field == "margin": return f"{v:.2f}%"
    if field == "max_leverage": return f"{v:.2f} to 1.00"
    if field == "commitment": return f"${v:,} million"
    y, m, d = v; return f"{MONTHS[m-1]} {d}, {y}"

def para(r, pool, n):
    return "\n\n".join(r.sample(pool, n))

def clause(field, v, old=None):
    if field == "margin": return f'the definition of "Applicable Margin" is amended so that the Applicable Margin for SOFR Loans is {fmt(field, v)} per annum'
    if field == "maturity": return f'the definition of "Maturity Date" is amended to read "{fmt(field, v)}"'
    if field == "commitment": return f"the Aggregate Revolving Commitment is changed to {fmt(field, v)}"
    return f"Section 7.11(a) is amended so that the Consolidated Leverage Ratio as of the last day of any fiscal quarter shall not exceed {fmt(field, v)}"

def make(seed, big=False):
    r = random.Random(seed)
    co = NAMES[seed % len(NAMES)]; agent = r.choice(AGENTS); short = co.split()[0]
    y0 = 2023
    orig = dict(margin=r.choice([2.00, 2.25, 2.50, 2.75]), maturity=(y0 + 5, r.choice([3, 6, 9, 12]), r.choice([28, 30, 15])),
                commitment=r.choice([250, 300, 350, 400, 500]), max_leverage=r.choice([3.50, 3.75, 4.00]))
    if orig["maturity"][1] in (6, 9) and orig["maturity"][2] == 31: orig["maturity"] = (orig["maturity"][0], orig["maturity"][1], 30)
    # three amendments; every field changed by at least one, some by two
    changes = {1: [], 2: [], 3: []}
    for f in FIELDS: changes[r.choice([1, 2, 3])].append(f)
    extra = r.choice(FIELDS); ks = [k for k in (1, 2, 3) if extra not in changes[k]]; changes[r.choice(ks)].append(extra)
    for k in (1, 2, 3):
        if not changes[k]: changes[k].append(r.choice(FIELDS))
        changes[k] = sorted(set(changes[k]), key=FIELDS.index)
    cur = dict(orig); history = {f: [orig[f]] for f in FIELDS}; amend_vals = {}
    dates = {1: (2024, r.randint(3, 9), r.randint(1, 27)), 2: (2025, r.randint(2, 9), r.randint(1, 27)), 3: (2026, r.randint(2, 8), r.randint(1, 27))}
    for k in (1, 2, 3):
        amend_vals[k] = {}
        for f in changes[k]:
            while True:
                if f == "margin": v = round(cur[f] + r.choice([-0.50, -0.25, 0.25, 0.50]), 2)
                elif f == "max_leverage": v = round(cur[f] + r.choice([-0.50, -0.25, 0.25, 0.50]), 2)
                elif f == "commitment": v = cur[f] + r.choice([-50, 50, 75, 100])
                else: v = (cur[f][0] + r.choice([1, 2]), cur[f][1], cur[f][2])
                if v not in history[f] and (f != "margin" or 1.0 <= v <= 4.0) and (f != "max_leverage" or 2.5 <= v <= 5.0): break
            amend_vals[k][f] = v; cur[f] = v; history[f].append(v)
    hidden = r.choice([1, 2, 3])          # the amendment filed only as an exhibit inside a 10-Q
    # annual report (FY2026, after all amendments) misstates one field with an older value
    wrong_f = r.choice([f for f in FIELDS if len(history[f]) > 1]); wrong_v = history[wrong_f][-2]
    # unsigned draft (Amendment No. 4) proposes new values for two fields
    draft = {}
    for f in r.sample(FIELDS, 2):
        if f == "margin": draft[f] = round(cur[f] - 0.50, 2)
        elif f == "max_leverage": draft[f] = round(cur[f] + 0.25, 2)
        elif f == "commitment": draft[f] = cur[f] + 100
        else: draft[f] = (cur[f][0] + 1, cur[f][1], cur[f][2])
    files = {}; titles = {}
    def d(t): return f"{MONTHS[t[1]-1]} {t[2]}, {t[0]}"
    ca = [f"CREDIT AGREEMENT\n\ndated as of {d((y0, 5, 14))}\n\namong {co.upper()}, INC., as Borrower,\nthe Lenders party hereto, and\n{agent.upper()}, as Administrative Agent",
          "ARTICLE I. DEFINITIONS\n\n" + para(r, FILLER, 2),
          f'"Applicable Margin" means, for SOFR Loans, {fmt("margin", orig["margin"])} per annum.\n\n"Maturity Date" means {fmt("maturity", orig["maturity"])}.\n\n"Aggregate Revolving Commitment" means {fmt("commitment", orig["commitment"])}.',
          "ARTICLE II. THE CREDITS\n\n" + para(r, FILLER, 2),
          f"Section 7.11 Financial Covenants. (a) Consolidated Leverage Ratio. The Borrower will not permit the Consolidated Leverage Ratio as of the last day of any fiscal quarter to exceed {fmt('max_leverage', orig['max_leverage'])}.",
          "ARTICLE IX. MISCELLANEOUS\n\n" + para(r, FILLER, 3)]
    files["credit_agreement_2023.txt"] = "\n\n".join(ca); titles["credit_agreement_2023.txt"] = f"Credit Agreement, {d((y0, 5, 14))}"
    ordinal = {1: "FIRST", 2: "SECOND", 3: "THIRD"}
    def amendment_text(k):
        cl = "; and\n\n".join(f"({chr(97+i)}) {clause(f, amend_vals[k][f])}" for i, f in enumerate(changes[k]))
        return (f"{ordinal[k]} AMENDMENT TO CREDIT AGREEMENT\n\nThis {ordinal[k].title()} Amendment (this \"Amendment\") is entered into as of {d(dates[k])} among {co}, Inc., the Lenders party hereto and {agent}, as Administrative Agent.\n\n"
                f"SECTION 1. Amendments. Effective as of the date first written above, the Credit Agreement is hereby amended as follows:\n\n{cl}.\n\n"
                f"SECTION 2. Conditions to Effectiveness. This Amendment shall become effective on the date on which the Administrative Agent shall have received counterparts hereof duly executed by the Borrower and the Required Lenders, which condition was satisfied on the date hereof.\n\n"
                f"SECTION 3. Miscellaneous. {r.choice(FILLER)}\n\n[Signature pages follow. Executed by all parties.]")
    amend_file = {}
    vague = ["Letter agreement with lenders, {m} {y}", "Lender correspondence, {m} {y}", "Bank documents, {m} {y}"]
    for k in (1, 2, 3):
        if k == hidden: continue
        nm = f"amendment_{k}_{dates[k][0]}.txt" if r.random() < 0.5 else f"lender_letter_{dates[k][0]}_{dates[k][1]:02d}.txt"
        files[nm] = amendment_text(k); amend_file[k] = nm
        titles[nm] = (f"{ordinal[k].title()} Amendment to Credit Agreement" if nm.startswith("amend") else r.choice(vague).format(m=MONTHS[dates[k][1]-1], y=dates[k][0]))
    # quarterly reports 2024-2026 Q1-Q3; only the one for the hidden amendment's quarter carries it, as Exhibit 10.1 at the end
    hy = dates[hidden][0]; hq = (dates[hidden][1] - 1) // 3 + 1
    def opsr():
        return para(r, OPS, 1) + f" Revenue was ${r.randint(80, 400)}.{r.randint(0, 9)} million, and operating income was ${r.randint(5, 60)}.{r.randint(0, 9)} million."
    for yy in (range(2017, 2027) if big else (2024, 2025, 2026)):
        for q in (1, 2, 3):
            ex = (yy, q) == (hy, hq)
            tenq = [f"UNITED STATES SECURITIES AND EXCHANGE COMMISSION\nFORM 10-Q\nQUARTERLY REPORT for the quarter ended {['March 31', 'June 30', 'September 30'][q-1]}, {yy}\n{co}, Inc.",
                    "PART I. FINANCIAL INFORMATION\n\nItem 2. Management's Discussion and Analysis of Financial Condition and Results of Operations\n\n" + opsr() + "\n\n" + para(r, OPS, 8),
                    "Liquidity and Capital Resources\n\nWe maintain a senior secured revolving credit facility with a syndicate of lenders. As of the end of the quarter we were in compliance with all covenants under the facility. " + r.choice(OPS),
                    "PART II. OTHER INFORMATION\n\nItem 1. Legal Proceedings\n\n" + para(r, OPS, 4) + "\n\nItem 1A. Risk Factors\n\n" + para(r, OPS, 4),
                    "Item 6. Exhibits\n\n" + ("10.1 Amendment to Credit Agreement (filed herewith)\n" if ex else "") + "31.1 Certification of Chief Executive Officer\n31.2 Certification of Chief Financial Officer\n32.1 Section 1350 Certifications",
                    "SIGNATURES\n\nPursuant to the requirements of the Securities Exchange Act of 1934, the registrant has duly caused this report to be signed on its behalf by the undersigned thereunto duly authorized."]
            if ex: tenq.append("EXHIBIT 10.1\n\n" + amendment_text(hidden))
            nm = f"form_10q_q{q}_{yy}.txt"; files[nm] = "\n\n".join(tenq); titles[nm] = f"Quarterly report (Form 10-Q), Q{q} {yy}"
            if ex: amend_file[hidden] = nm
    def terms_at(yy):
        t = dict(orig)
        for k in (1, 2, 3):
            if dates[k][0] <= yy: t.update(amend_vals[k])
        return t
    for yy in (2024, 2025):
        t = terms_at(yy)
        files[f"form_10k_{yy}.txt"] = "\n\n".join([f"FORM 10-K\nANNUAL REPORT for the fiscal year ended December 31, {yy}\n{co}, Inc.", "Item 7. Management's Discussion and Analysis\n\n" + opsr() + "\n\n" + para(r, OPS, 5),
            f"Credit Facility. Our revolving credit facility, as amended, provides for aggregate commitments of {fmt('commitment', t['commitment'])}, matures on {fmt('maturity', t['maturity'])} and bears interest at SOFR plus an applicable margin of {fmt('margin', t['margin'])}. The facility requires us to maintain a Consolidated Leverage Ratio not exceeding {fmt('max_leverage', t['max_leverage'])}.",
            "Item 1A. Risk Factors\n\n" + para(r, OPS, 4)])
        titles[f"form_10k_{yy}.txt"] = f"Annual report (Form 10-K), fiscal {yy}"
    if big:
        for yy in range(2017, 2023):
            pt = dict(margin=r.choice([1.75, 2.0, 2.25, 3.0]), maturity=(yy + 4, 6, 30), commitment=r.choice([150, 200, 225]), max_leverage=r.choice([3.0, 3.25, 4.25]))
            files[f"form_10k_{yy}.txt"] = "\n\n".join([f"FORM 10-K\nANNUAL REPORT for the fiscal year ended December 31, {yy}\n{co}, Inc.", "Item 7. Management's Discussion and Analysis\n\n" + opsr() + "\n\n" + para(r, OPS, 5),
                f"Credit Facility. Our revolving credit facility with Granite Point Bank provides for aggregate commitments of {fmt('commitment', pt['commitment'])}, matures on {fmt('maturity', pt['maturity'])} and bears interest at LIBOR plus {fmt('margin', pt['margin'])}. The facility requires a Consolidated Leverage Ratio not exceeding {fmt('max_leverage', pt['max_leverage'])}.",
                "Item 1A. Risk Factors\n\n" + para(r, OPS, 4)])
            titles[f"form_10k_{yy}.txt"] = f"Annual report (Form 10-K), fiscal {yy}"
        files["payoff_letter_2023.txt"] = f"PAYOFF LETTER\n\nMay 14, 2023\n\nGranite Point Bank confirms that upon receipt of the payoff amount, all obligations of {co}, Inc. under the 2017 credit facility are paid in full and that facility is terminated.\n\n{r.choice(FILLER)}"
        titles["payoff_letter_2023.txt"] = "Payoff letter, May 2023"
        for yy in range(2019, 2027):
            for q in (1, 2, 3, 4):
                nm = f"board_minutes_{yy}_q{q}.txt"
                files[nm] = f"MINUTES OF THE BOARD OF DIRECTORS, Q{q} {yy}\n\n" + para(r, OPS, 4); titles[nm] = f"Board minutes, Q{q} {yy}"
    # expired covenant waiver (temporary relief for Q1-Q2 2026 only)
    wv = round(cur["max_leverage"] + 0.75, 2)
    files["lender_letter_2026_01.txt"] = (f"LIMITED WAIVER AND CONSENT\n\nDated January 22, 2026\n\n{co}, Inc. and {agent}, as Administrative Agent, acting with the consent of the Required Lenders, agree as follows.\n\n"
        f"1. Temporary covenant relief. For the fiscal quarters ending March 31, 2026 and June 30, 2026 only, the maximum Consolidated Leverage Ratio under Section 7.11(a) shall be {fmt('max_leverage', wv)}.\n\n"
        f"2. Reversion. Commencing with the fiscal quarter ending September 30, 2026, the Consolidated Leverage Ratio covenant shall revert to the level set forth in Section 7.11(a) of the Credit Agreement, as amended, without any further action.\n\n"
        f"3. No other changes. Except as expressly set forth herein, the Credit Agreement remains unchanged and in full force and effect. {r.choice(FILLER)}")
    titles["lender_letter_2026_01.txt"] = "Lender correspondence, January 2026"
    # fourth amendment: signed in December 2026 but effective only on 1 March 2027
    ff = r.choice(["margin", "commitment"]); fv = round(cur[ff] - 0.25, 2) if ff == "margin" else cur[ff] + 150
    files["amendment_4_2026.txt"] = (f"FOURTH AMENDMENT TO CREDIT AGREEMENT\n\nThis Fourth Amendment is entered into as of December 11, 2026 among {co}, Inc., the Lenders party hereto and {agent}, as Administrative Agent.\n\n"
        f"SECTION 1. Amendment. With effect from the Fourth Amendment Effective Date, {clause(ff, fv)}.\n\n"
        f"SECTION 2. Fourth Amendment Effective Date. The amendment in Section 1 shall take effect on March 1, 2027 (the \"Fourth Amendment Effective Date\"). Until the Fourth Amendment Effective Date, the Credit Agreement as previously amended continues to apply without change.\n\n"
        f"SECTION 3. Miscellaneous. {r.choice(FILLER)}\n\n[Signature pages follow. Executed by all parties.]")
    titles["amendment_4_2026.txt"] = "Fourth Amendment to Credit Agreement"
    tenk_terms = {f: (wrong_v if f == wrong_f else cur[f]) for f in FIELDS}
    tenk = [f"FORM 10-K\nANNUAL REPORT for the fiscal year ended December 31, 2026\n{co}, Inc.",
            "Item 7. Management's Discussion and Analysis\n\n" + para(r, OPS, 4),
            f"Credit Facility. Our revolving credit facility, as amended, provides for aggregate commitments of {fmt('commitment', tenk_terms['commitment'])}, matures on {fmt('maturity', tenk_terms['maturity'])} and bears interest at SOFR plus an applicable margin of {fmt('margin', tenk_terms['margin'])}. "
            f"The facility requires us to maintain a Consolidated Leverage Ratio not exceeding {fmt('max_leverage', tenk_terms['max_leverage'])}. We were in compliance with all covenants as of December 31, 2026.",
            "Item 1A. Risk Factors\n\n" + para(r, OPS, 3)]
    files["form_10k_2026.txt"] = "\n\n".join(tenk); titles["form_10k_2026.txt"] = "Annual report (Form 10-K), fiscal 2026"
    dr = "; ".join(clause(f, v) for f, v in draft.items())
    files["draft_fifth_amendment.txt"] = (f"DRAFT 3 - FOR DISCUSSION PURPOSES ONLY - NOT FOR EXECUTION\n\nFIFTH AMENDMENT TO CREDIT AGREEMENT (Proposed)\n\nBorrower's counsel mark-up, circulated {d((2026, 11, 20))}. Subject to lender credit approval. No party is bound by this draft.\n\n"
                                            f"Proposed changes: {dr}.\n\n[Signature pages intentionally omitted]")
    titles["draft_fifth_amendment.txt"] = "Fifth Amendment to Credit Agreement"
    distract = {"employee_handbook_2026.txt": ("Employee handbook 2026", OPS + FILLER), "marketing_plan_2027.txt": ("Marketing plan 2027", OPS),
                "board_minutes_2026_09.txt": ("Board minutes, September 2026", OPS), "insurance_schedule.txt": ("Insurance schedule", FILLER),
                "it_vendor_contract.txt": ("IT services agreement", FILLER), "press_release_q3_2026.txt": ("Press release, Q3 2026 results", OPS)}
    for nm in list(distract):
        t, pool = distract[nm]; files[nm] = t.upper() + "\n\n" + para(r, pool, 4); titles[nm] = t
    truth = dict(company=co, waiver=dict(max_leverage=wv), future={ff: fv}, current={f: cur[f] for f in FIELDS}, history=history, draft=draft, hidden_amendment=hidden,
                 hidden_file=amend_file[hidden], changes=changes,
                 discrepancy=dict(file="form_10k_2026.txt", field=wrong_f, stated=wrong_v, actual=cur[wrong_f]),
                 source={f: next((amend_file[k] for k in (3, 2, 1) if f in changes[k]), "credit_agreement_2023.txt") for f in FIELDS})
    for f in FIELDS:
        if f == "maturity": truth["current"][f] = "%04d-%02d-%02d" % cur[f]
    order = list(files); r.shuffle(order)
    return dict(id=f"c{seed:02d}", files={n: files[n] for n in order}, titles={n: titles[n] for n in order}, truth=truth)

if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    big = len(sys.argv) > 2 and sys.argv[2] == "big"
    for s in range(N):
        c = make(s, big); p = os.path.join(HERE, "cases_big" if big else "cases", c["id"]); os.makedirs(p, exist_ok=True)
        for n, t in c["files"].items(): open(os.path.join(p, n), "w").write(t)
        json.dump(dict(titles=c["titles"], truth=c["truth"]), open(os.path.join(p, "case.json"), "w"), indent=1, default=str)
        print(c["id"], c["truth"]["company"], "hidden=A%d" % c["truth"]["hidden_amendment"], c["truth"]["changes"], "10K wrong:", c["truth"]["discrepancy"]["field"], sum(len(t) for t in c["files"].values()), "chars")
