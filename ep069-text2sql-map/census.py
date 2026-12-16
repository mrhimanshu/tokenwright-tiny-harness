"""EP069 world 2: a Census-style catalog like Neo4j's BigQuery case. 264 near-identical wide tables
(survey year x 1-year/5-year x geography level), each with the same ~250 columns. 6 questions with reference SQL.
build() writes census.db + census_catalog.json (deterministic, seed 6902)."""
import hashlib, json, os, random, sqlite3


def hs(*a):
    return int(hashlib.md5(repr(a).encode()).hexdigest()[:8], 16)

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "census.db")
CAT = os.path.join(HERE, "census_catalog.json")
WORDS = {"acs": "american community survey", "5yr": "5 year estimates", "1yr": "1 year estimates", "zcta": "zip code tabulation area",
         "cbsa": "metro area", "puma": "public use microdata area", "cd": "congressional district", "sd": "school district"}
SYSTEM = ("You are a data analyst agent. The warehouse is a SQLite copy of a public Census catalog: hundreds of near-identical wide tables "
          "(one per survey year, 1-year or 5-year estimates, and geography level), each with about 250 columns. "
          "Work on your own; nobody will answer questions. Answer the user's question by finding the right table and columns, "
          "checking your query with run_sql, and then calling final_answer with ONE SQLite query whose result is the answer.")
YEARS = list(range(2010, 2021))
GEOS = [("state", "US states", 40), ("county", "counties", 90), ("place", "cities and towns", 30), ("zcta", "ZIP code tabulation areas", 60),
        ("tract", "census tracts", 30), ("cbsa", "metro and micro areas", 25), ("puma", "public use microdata areas", 20), ("cd", "congressional districts", 25),
        ("sd", "unified school districts", 20), ("county_sub", "county subdivisions", 20), ("urban_area", "urban areas", 15), ("region", "census regions", 4)]
SCHEMAS = {"acs": "American Community Survey tables: one table per survey year, estimate type (1-year or 5-year) and geography level"}

# ~250 columns: (name, comment)
BASE = [("geo_id", "Geography id (primary key)"), ("geo_name", "Geography name, e.g. 'Franklin County, Ohio'"), ("state_name", "State the geography is in")]
GROUPS = {
    "pop": ["total population", "male population", "female population", "population under 5", "population 5 to 17", "population 18 to 24",
            "population 25 to 34", "population 35 to 44", "population 45 to 54", "population 55 to 64", "population 65 and over", "white population",
            "black population", "asian population", "hispanic population", "two or more races", "foreign born population", "native born population",
            "veterans", "disabled population"],
    "median": ["median age", "median household income", "median family income", "median earnings", "median gross rent", "median home value",
               "median rooms", "median year structure built", "median commute minutes", "median monthly owner costs"],
    "hh": ["households", "family households", "married couple households", "single parent households", "households with children",
           "households with seniors", "households one person", "households with computer", "households with broadband", "households no vehicle",
           "households one vehicle", "households two plus vehicles", "households receiving food stamps", "households public assistance",
           "households social security", "households retirement income"],
    "inc": ["income per capita", "aggregate household income", "income under 10k", "income 10k to 25k", "income 25k to 50k", "income 50k to 75k",
            "income 75k to 100k", "income 100k to 150k", "income 150k to 200k", "income 200k plus", "gini index", "poverty count", "poverty children",
            "poverty seniors", "income in past 12 months below poverty"],
    "hous": ["housing units", "occupied housing units", "vacant housing units", "owner occupied units", "renter occupied units", "units built before 1950",
             "units built 1950 to 1979", "units built 1980 to 1999", "units built 2000 plus", "single family units", "units in 2 to 4 unit buildings",
             "units in 5 plus unit buildings", "mobile homes", "units lacking plumbing", "units lacking kitchen", "rent burden over 30 pct",
             "rent burden over 50 pct", "mortgage holders", "units no mortgage"],
    "comm": ["workers 16 and over", "commute drove alone", "commute carpool", "commute public transit", "commute walked", "commute bicycle",
             "commute worked from home", "commute other means", "commute under 10 min", "commute 10 to 29 min", "commute 30 to 59 min", "commute 60 plus min",
             "aggregate travel time"],
    "edu": ["population 25 and over", "less than high school", "high school graduate", "some college", "associate degree", "bachelors degree",
            "graduate degree", "enrolled in school", "enrolled in college", "enrolled in kindergarten to 12"],
    "emp": ["civilian labor force", "employed", "unemployed", "not in labor force", "armed forces", "employed in management", "employed in service",
            "employed in sales and office", "employed in construction", "employed in production", "employed in agriculture", "employed in manufacturing",
            "employed in retail", "employed in healthcare", "employed in education", "employed in public administration", "self employed",
            "government workers", "private wage workers", "unpaid family workers"],
    "ins": ["with health insurance", "no health insurance", "private insurance", "public insurance", "medicare", "medicaid"],
    "lang": ["speak only english", "speak spanish", "speak other indo european", "speak asian languages", "limited english households"],
}


def columns():
    cols = list(BASE)
    for g, items in GROUPS.items():
        for it in items:
            nm = (it if g == "median" else g + "_" + it).replace(" ", "_").replace("-", "_")
            unit = " (minutes)" if "commute minutes" in it else (" (US dollars)" if any(x in it for x in ("income", "earnings", "rent", "value", "costs")) and g in ("median", "inc") and "count" not in it and "under" not in it and "plus" not in it and "to " not in it else "")
            cols.append((nm, f"{it.capitalize()}{unit}, estimate"))
    # margin-of-error columns for the medians, like the real ACS tables
    for it in GROUPS["median"]:
        cols.append(("moe_" + it.replace(" ", "_"), f"Margin of error for {it}"))
    # pad with annotation/flag columns up to ~250
    k = 0
    while len(cols) < 250:
        k += 1
        cols.append((f"ann_{k:03d}", f"Annotation flag {k} for the estimate columns (legacy)"))
    return cols


COLS = columns()
STATES = ["Ohio", "Illinois", "Texas", "California", "New York", "Georgia", "Washington", "Colorado", "Michigan", "Arizona", "Pennsylvania",
          "Florida", "North Carolina", "Virginia", "Tennessee", "Indiana", "Missouri", "Wisconsin", "Minnesota", "Oregon", "Kentucky", "Alabama",
          "Iowa", "Kansas", "Nebraska", "Utah", "Nevada", "New Mexico", "Idaho", "Montana", "Maine", "Vermont", "Oklahoma", "Arkansas",
          "Louisiana", "Mississippi", "South Carolina", "Maryland", "Massachusetts", "New Jersey"]
SPECIAL = [("Cook", "Illinois"), ("Harris", "Texas"), ("Los Angeles", "California"), ("Kings", "New York"), ("Fulton", "Georgia"),
           ("King", "Washington"), ("Denver", "Colorado"), ("Maricopa", "Arizona"), ("Oakland", "Michigan"), ("Franklin", "Ohio"),
           ("Cuyahoga", "Ohio"), ("Hamilton", "Ohio"), ("Summit", "Ohio"), ("Travis", "Texas"), ("Dallas", "Texas"), ("Wayne", "Michigan"),
           ("Kent", "Michigan"), ("Pima", "Arizona"), ("Boulder", "Colorado"), ("Pierce", "Washington"), ("Spokane", "Washington"),
           ("Cobb", "Georgia"), ("DeKalb", "Georgia"), ("Orange", "California"), ("San Diego", "California"), ("Queens", "New York"),
           ("Erie", "New York"), ("DuPage", "Illinois"), ("Lake", "Illinois"), ("Allegheny", "Pennsylvania")]
GENERIC = ["Washington", "Jefferson", "Franklin", "Lincoln", "Madison", "Clark", "Marion", "Monroe", "Greene", "Union", "Warren", "Butler",
           "Montgomery", "Polk", "Adams", "Jackson", "Lawrence", "Clay", "Fayette", "Douglas"]
OHIO_GENERIC = {"Franklin", "Hamilton", "Summit"}


def geo_rows(geo, n, rng):
    out = []
    if geo == "state":
        return [(f"04000US{i:02d}", nm, nm) for i, nm in enumerate(STATES[:n])]
    if geo == "county":
        pairs = list(SPECIAL)
        i = 0
        while len(pairs) < n:
            c, st = GENERIC[i % len(GENERIC)], STATES[(i * 7) % 12 + 10]
            i += 1
            if (c, st) not in pairs:
                pairs.append((c, st))
        return [(f"05000US{k:05d}", f"{c} County, {st}", st) for k, (c, st) in enumerate(pairs[:n])]
    for i in range(n):
        st = STATES[i % len(STATES)]
        lab = {"zcta": f"ZCTA5 {43000 + i * 37:05d}", "cd": f"Congressional District {i % 9 + 1}, {st}"}.get(geo, f"{geo.replace('_', ' ').title()} {i + 1}, {st}")
        out.append((f"{geo}{i:05d}", lab, st))
    return out


def values(rng, scale, year, geo_key):
    r = random.Random(hs(geo_key, "base"))  # stable per geography across years
    pop = int(r.uniform(0.3, 3.0) * scale)
    growth = (1 + r.uniform(-0.004, 0.02)) ** (year - 2010)
    v = {}
    for nm, _ in COLS[3:]:
        if nm.startswith("median_"):
            base = {"median_age": r.uniform(31, 48), "median_household_income": r.uniform(38000, 98000), "median_family_income": r.uniform(45000, 120000),
                    "median_earnings": r.uniform(28000, 60000), "median_gross_rent": r.uniform(650, 1900), "median_home_value": r.uniform(110000, 650000),
                    "median_rooms": r.uniform(4.2, 6.5), "median_year_structure_built": r.uniform(1955, 1995), "median_commute_minutes": r.uniform(18, 34),
                    "median_monthly_owner_costs": r.uniform(900, 2600)}[nm]
            inflate = 1.0 if nm in ("median_age", "median_rooms", "median_year_structure_built", "median_commute_minutes") else (1 + r.uniform(0.01, 0.045)) ** (year - 2010)
            if nm == "median_age":
                inflate = 1 + 0.003 * (year - 2010)
            x = base * inflate * rng.uniform(0.99, 1.01)
            v[nm] = round(x, 1) if nm in ("median_age", "median_rooms", "median_commute_minutes") else int(round(x))
        elif nm.startswith("moe_"):
            v[nm] = int(rng.uniform(50, 3000))
        elif nm.startswith("ann_"):
            v[nm] = rng.choice([None, 0, 1])
        elif nm == "inc_gini_index":
            v[nm] = round(r.uniform(0.38, 0.52), 4)
        elif nm == "pop_total_population":
            v[nm] = int(pop * growth)
        else:
            share = random.Random(hs(geo_key, nm)).uniform(0.005, 0.6)
            if nm == "comm_commute_worked_from_home":
                share = random.Random(hs(geo_key, nm)).uniform(0.02, 0.09) * (1 + (3.0 if year >= 2020 else 0) * rng.uniform(0.5, 1))
            if nm == "comm_workers_16_and_over":
                share = 0.48
            v[nm] = int(pop * growth * share * rng.uniform(0.97, 1.03))
    return v


QUESTIONS = [
    ("c01", "Using the 2018 American Community Survey 5-year estimates, which 5 counties had the highest median household income? Give names and incomes.",
     "SELECT geo_name, median_household_income FROM acs_2018_5yr_county ORDER BY median_household_income DESC LIMIT 5"),
    ("c02", "In the 2019 1-year estimates, which state had the highest share of workers (16 and over) who worked from home? Give the state and the share.",
     "SELECT geo_name, ROUND(1.0*comm_commute_worked_from_home/comm_workers_16_and_over,4) s FROM acs_2019_1yr_state ORDER BY s DESC LIMIT 1"),
    ("c03", "What was the total population of all Ohio counties combined in the 2016 5-year estimates?",
     "SELECT SUM(pop_total_population) FROM acs_2016_5yr_county WHERE state_name='Ohio'"),
    ("c04", "By how many dollars did the median gross rent of Cook County, Illinois change between the 2012 and the 2018 5-year estimates?",
     "SELECT b.median_gross_rent - a.median_gross_rent FROM acs_2012_5yr_county a JOIN acs_2018_5yr_county b ON a.geo_id=b.geo_id WHERE a.geo_name='Cook County, Illinois'"),
    ("c05", "How many ZIP code tabulation areas had a median age above 45 in the 2017 5-year estimates?",
     "SELECT COUNT(*) FROM acs_2017_5yr_zcta WHERE median_age > 45"),
    ("c06", "Which county had the most households receiving food stamps in the 2015 5-year estimates, and how many?",
     "SELECT geo_name, hh_households_receiving_food_stamps FROM acs_2015_5yr_county ORDER BY hh_households_receiving_food_stamps DESC LIMIT 1"),
]


def build(seed=6902):
    rng = random.Random(seed)
    if os.path.exists(DB):
        os.remove(DB)
    con = sqlite3.connect(DB)
    tables = []
    needed = {"acs_2018_5yr_county", "acs_2019_1yr_state", "acs_2016_5yr_county", "acs_2012_5yr_county", "acs_2017_5yr_zcta", "acs_2015_5yr_county"}
    for y in YEARS:
        for sv in ("1yr", "5yr"):
            for geo, gdesc, n in GEOS:
                name = f"acs_{y}_{sv}_{geo}"
                comment = f"American Community Survey {y} {'1-year' if sv == '1yr' else '5-year'} estimates, {gdesc} (geography level: {geo.replace('_', ' ')})."
                con.execute(f"CREATE TABLE {name} (" + ", ".join(f"{c} {'TEXT' if c in ('geo_id', 'geo_name', 'state_name') else 'REAL'}" for c, _ in COLS) + ")")
                nrows = n if name in needed else min(n, 6)
                rows = []
                for gid, gname, st in geo_rows(geo, n, rng)[:nrows]:
                    v = values(rng, {"state": 4e6, "county": 3e5, "region": 6e7}.get(geo, 4e4), y, (geo, gid))
                    rows.append((gid, gname, st) + tuple(v[c] for c, _ in COLS[3:]))
                con.executemany(f"INSERT INTO {name} VALUES ({','.join('?' * len(COLS))})", rows)
                tables.append({"name": name, "comment": comment, "schema": "acs", "deprecated": False,
                               "columns": [{"name": c, "type": "TEXT" if c in ("geo_id", "geo_name", "state_name") else "REAL", "comment": cm} for c, cm in COLS],
                               "fks": []})
    con.commit()
    answers = {q: [list(r) for r in con.execute(sql).fetchall()] for q, _, sql in QUESTIONS}
    con.close()
    cat = {"schemas": SCHEMAS, "tables": tables, "answers": answers}
    json.dump(cat, open(CAT, "w"))
    return cat


if __name__ == "__main__":
    import hashlib
    cat = build()
    print(len(cat["tables"]), "tables x", len(COLS), "columns")
    for q, a in cat["answers"].items():
        print(q, a)
