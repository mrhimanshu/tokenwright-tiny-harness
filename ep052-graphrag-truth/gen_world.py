"""EP052: build a fictional wiki (no model can have memorised it) + ground-truth questions.
Writes world.json (facts), wiki/<slug>.md (articles with [[links]]), questions.json."""
import json, random, re, pathlib

import sys
BIG = len(sys.argv) > 1 and sys.argv[1] == "big"
R = random.Random(52)
OUT = pathlib.Path(__file__).parent
SFX = "_big" if BIG else ""
NT, NU, NP, NC, NA = (40, 24, 330, 220, 70) if BIG else (16, 5, 42, 32, 11)
SYL_A = ["Bren", "Kess", "Varn", "Orl", "Tamb", "Quill", "Dov", "Hal", "Mer", "Sord", "Ilv", "Corr", "Fenn", "Gald", "Pell", "Rusk", "Ashd", "Wend", "Yarr", "Lom"]
SYL_B = ["mark", "ford", "holt", "wick", "by", "stead", "mere", "field", "haven", "moor", "ton", "dale"]
FIRST = ["Ada", "Bram", "Cora", "Dmitri", "Elin", "Farid", "Greta", "Hugo", "Ines", "Jonas", "Kaia", "Leon", "Mira", "Nils", "Odile", "Pavel",
         "Rhea", "Soren", "Talia", "Ugo", "Vera", "Wim", "Xenia", "Yusuf", "Zora", "Anouk", "Bastian", "Celine", "Dario", "Esme", "Felix",
         "Hanne", "Ivo", "Juno", "Kofi", "Lotte", "Matteo", "Nadia", "Otto", "Priya", "Rafael", "Saskia"]
LAST = ["Arkwell", "Brisco", "Calloway", "Dunmore", "Everly", "Faraday", "Grieve", "Hollis", "Ingram", "Jessup", "Kittering", "Lacroix",
        "Marlow", "Nettle", "Oakes", "Pemberton", "Quayle", "Rook", "Sallow", "Thorne", "Underhill", "Vance", "Whitlock", "Yardley",
        "Ziegler", "Ashby", "Blackwood", "Crane", "Delacourt", "Ellery", "Fennimore", "Garrow", "Hartigan", "Ives", "Jarrow", "Kell",
        "Larkin", "Mortlake", "Norwood", "Orme", "Prentice", "Ravel"]
INDUSTRIES = {"robotics": "industrial robots", "food": "packaged foods", "rail": "rail signalling systems", "textiles": "technical fabrics",
              "software": "accounting software", "energy": "small hydro turbines", "pharma": "generic medicines", "optics": "camera lenses"}
STEMS = ["Orlen", "Kestrel", "Vantor", "Halden", "Merrow", "Sable", "Tamber", "Quorra", "Dovan", "Ilmar", "Corvane", "Pellam", "Ruskin", "Ashgrove", "Wendt"] + (["Brightwater", "Calder", "Eskdale", "Fallow", "Granger", "Hesketh", "Inchmore", "Jessamy", "Kirkby", "Lindqvist", "Marden", "Northam", "Oxley", "Penrose", "Radley", "Selwyn", "Tolland", "Upham", "Verity", "Wexford"] if BIG else [])
SUFFIX = {"robotics": "Robotics", "food": "Foods", "rail": "Rail", "textiles": "Textiles", "software": "Software", "energy": "Hydro", "pharma": "Pharma", "optics": "Optics"}

def uniq_names(gen, n):
    out = []
    while len(out) < n:
        x = gen()
        if x not in out:
            out.append(x)
    return out

rivers = uniq_names(lambda: "River " + R.choice(["Vell", "Ostra", "Brisk", "Tolle", "Amber", "Kerran", "Sille", "Moraine"]), 8 if BIG else 5)
towns = uniq_names(lambda: R.choice(SYL_A) + R.choice(SYL_B), NT)
regions = ["Northmarch", "Lowfold", "Eastreach"]
world = {"rivers": {}, "towns": {}, "universities": {}, "people": {}, "companies": {}}
for r in rivers:
    world["rivers"][r] = {"length_km": R.randint(60, 420)}
for i, t in enumerate(towns):
    world["towns"][t] = {"region": regions[i % 3], "river": rivers[i % len(rivers)] if i < (32 if BIG else 13) else None,
                         "founded": R.randint(1100, 1750), "population": R.randint(4, 180) * 1000}
unis = [f"University of {t}" for t in R.sample(towns, NU - 1)] + ["Lowfold Institute of Technology"]
for u in unis:
    town = u.replace("University of ", "") if u.startswith("University of ") else R.choice(towns)
    world["universities"][u] = {"town": town, "founded": R.randint(1820, 1965)}
people = uniq_names(lambda: R.choice(FIRST) + " " + R.choice(LAST), NP)
for p in people:
    world["people"][p] = {"born": R.randint(1931, 1990), "birth_town": R.choice(towns), "university": R.choice(unis)}
companies = uniq_names(lambda: R.choice(STEMS) + " " + "|" + R.choice(list(INDUSTRIES)), NC)
founders = R.sample(people, NC)
for i, c in enumerate(companies):
    stem, ind = c.split(" |")
    name = f"{stem} {SUFFIX[ind]}"
    if name in world["companies"]:
        continue
    f = founders[i]
    fy = max(world["people"][f]["born"] + R.randint(24, 40), 1958)
    world["companies"][name] = {"industry": ind, "hq": R.choice(towns), "founded": min(fy, 2021), "founder": f,
                                "ceo": R.choice([p for p in people if p != f]), "ceo_since": None, "parent": None, "acquired": None}
names = list(world["companies"])
for c in names:
    d = world["companies"][c]
    d["ceo_since"] = R.randint(max(d["founded"] + 2, 2005), 2025)
for c in R.sample(names, NA):  # acquisitions (parent founded earlier, no cycles: parent never itself acquired)
    d = world["companies"][c]
    cands = [p for p in names if p != c and world["companies"][p]["parent"] is None and world["companies"][p]["founded"] < d["founded"]
             and not any(world["companies"][q]["parent"] == c for q in names)]
    if cands:
        d["parent"] = R.choice(cands)
        d["acquired"] = R.randint(d["founded"] + 3, 2025) if d["founded"] < 2022 else 2025

FILLER = {
    "robotics": ["Its arms are used on welding and packing lines.", "The firm sells mainly to car-parts makers.", "A service division maintains installed robots."],
    "food": ["Its best-known line is a range of oat crackers.", "Most of its output is sold through regional grocers.", "The company runs two bakeries and a cold store."],
    "rail": ["Its interlocking systems run on several branch lines.", "The firm also trains signalling engineers.", "Much of its work is upgrading older relay boxes."],
    "textiles": ["It weaves flame-resistant cloth for workwear.", "A small share of output goes to sailmakers.", "The mill dyes most of its yarn on site."],
    "software": ["Its ledger product is popular with small builders.", "The firm offers a payroll add-on.", "Support is run from a single office."],
    "energy": ["Its turbines are sized for mill races and weirs.", "The company also refurbishes old water wheels.", "Most installations are below one megawatt."],
    "pharma": ["It makes tablets and syrups under contract.", "A quality lab tests every batch.", "The firm exports to several neighbouring markets."],
    "optics": ["Its lenses are fitted to inspection cameras.", "The company grinds glass in its own workshop.", "A repair service handles older lenses."],
}

def L(x):
    return f"[[{x}]]"

art = {}
for r, d in world["rivers"].items():
    on = [t for t, td in world["towns"].items() if td["river"] == r]
    art[r] = {"Overview": f"The {r} is a river of the province, about {d['length_km']} km long.",
              "Course": "Along its course it flows through " + ", ".join(L(t) for t in on[:-1]) + f" and {L(on[-1])}." if len(on) > 1 else f"It flows through {L(on[0])}."}
for t, d in world["towns"].items():
    s = {"Overview": f"{t} is a town in the {d['region']} region, with about {d['population']:,} inhabitants.",
         "History": f"{t} was first recorded in {d['founded']}. " + (f"It grew up as a crossing point on the {L(d['river'])}." if d["river"] else "It lies on a plateau away from any large river.")}
    unis_here = [u for u, ud in world["universities"].items() if ud["town"] == t]
    if unis_here:
        s["Education"] = f"The town is home to the {L(unis_here[0])}."
    art[t] = s
for u, d in world["universities"].items():
    art[u] = {"Overview": f"The {u} is a public university in {L(d['town'])}, founded in {d['founded']}.",
              "Teaching": "It is known for engineering and applied sciences, and runs evening courses for working students."}
for p, d in world["people"].items():
    s = {"Early life": f"{p} (born {d['born']}) was born in {L(d['birth_town'])}. They studied at the {L(d['university'])}."}
    car = []
    for c, cd in world["companies"].items():
        if cd["founder"] == p:
            car.append(f"In {cd['founded']} they founded {L(c)}.")
        if cd["ceo"] == p:
            car.append(f"Since {cd['ceo_since']} they have been chief executive of {L(c)}.")
    s["Career"] = " ".join(car) if car else "They have worked as an engineer and consultant for several firms in the province."
    art[p] = s
for c, d in world["companies"].items():
    s = {"Overview": f"{c} is a maker of {INDUSTRIES[d['industry']]}, headquartered in {L(d['hq'])}.",
         "History": f"The company was founded in {d['founded']} by {L(d['founder'])}." + (f" In {d['acquired']} it was acquired by {L(d['parent'])} and now operates as a subsidiary." if d["parent"] else " It remains independent."),
         "Leadership": f"{L(d['ceo'])} has been chief executive since {d['ceo_since']}.",
         "Products": " ".join(R.sample(FILLER[d["industry"]], 2))}
    art[c] = s

def slug(x):
    return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")

wd = OUT / ("wiki" + SFX)
wd.mkdir(exist_ok=True)
for title, secs in art.items():
    (wd / f"{slug(title)}.md").write_text(f"# {title}\n\n" + "\n\n".join(f"## {k}\n{v}" for k, v in secs.items()) + "\n")

# ---------- questions (gold from world facts) ----------
C, P, T, U = world["companies"], world["people"], world["towns"], world["universities"]
Q = []
def add(kind, q, gold):
    Q.append({"id": f"{kind}_{sum(1 for x in Q if x['kind'] == kind) + 1}", "kind": kind, "q": q, "gold": gold})

for c in R.sample(names, 6):  # 2-hop
    add("hop2", f"In which town was the founder of {c} born?", [P[C[c]["founder"]]["birth_town"]])
sub = [c for c in names if C[c]["parent"] and T[C[C[c]["parent"]]["hq"]]["river"]]
for c in R.sample(sub, min(6, len(sub))):  # 3-hop
    add("hop3", f"Which river flows through the town where the parent company of {c} is headquartered?", [T[C[C[c]["parent"]]["hq"]]["river"]])
by_town = {}
for c in names:
    by_town.setdefault(C[c]["hq"], []).append(c)
multi = [t for t, cs in by_town.items() if len(cs) >= 2]
for t in R.sample(multi, min(6, len(multi))):  # list via backlinks
    add("list", f"Which companies are headquartered in {t}?", sorted(by_town[t]))
tries = 0
while sum(1 for x in Q if x["kind"] == "filter") < 6 and tries < 500:  # multi-hop filter
    tries += 1
    r = R.choice(rivers); y = R.choice([1975, 1985, 1990, 1995, 2000, 2005])
    g = sorted(c for c in names if T[C[c]["hq"]]["river"] == r and C[c]["founded"] < y)
    q = f"Which companies headquartered in a town on the {r} were founded before {y}?"
    if 2 <= len(g) <= (6 if BIG else 4) and g not in [x["gold"] for x in Q]:
        add("filter", q, g)
ucount = {u: sum(1 for c in names if P[C[c]["founder"]]["university"] == u) for u in unis}
for u in (R.sample([u for u in unis if 2 <= ucount[u] <= 8], 5) if BIG else unis):  # count via backlinks
    if ucount[u] >= 1:
        add("count", f"How many of the companies in this wiki were founded by someone who studied at the {u}?", [str(ucount[u])])
noco = [p for p in people if not any(C[c]["founder"] == p for c in names)]
for c in R.sample(names, 2):
    add("unanswerable", f"In what year did {c} first list its shares on a stock exchange?", [])
for t in R.sample(towns, 2):
    add("unanswerable", f"Who is the current mayor of {t}?", [])
for p in R.sample(noco, 2):
    add("unanswerable", f"Which company did {p} found?", [])

json.dump(world, open(OUT / f"world{SFX}.json", "w"), indent=1)
json.dump(Q, open(OUT / f"questions{SFX}.json", "w"), indent=1)
print(len(art), "articles,", len(Q), "questions:", {k: sum(1 for x in Q if x["kind"] == k) for k in dict.fromkeys(x["kind"] for x in Q)})
