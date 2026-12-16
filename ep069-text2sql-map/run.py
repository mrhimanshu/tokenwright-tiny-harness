"""EP069 lab: Text2SQL on a 233-table legacy warehouse. How should Claude get the schema?
usage: OUT=results_x.jsonl python run.py <model> <arms,comma> <reps> [qids,comma]
arms:
  explore = their baseline: list_schemas / list_tables / describe_table / run_sql
  full    = the whole schema (all tables, columns, comments; ~42K tokens) pasted in the system prompt (prompt-cached) + run_sql
  search  = plain retrieval: search_schema returns the top-5 matching tables with ALL their columns + run_sql
  map     = Neocarta-style layer: search_schema returns top-3 anchors + foreign-key neighbours, join paths, only the matching columns,
            and leaves out deprecated / backup / staging copies + run_sql
Every arm ends with final_answer(sql); we run that SQL and compare it to the reference answer."""
import copy, json, math, os, random, re, sqlite3, sys, threading, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["ANTHROPIC_API_KEY"] = open(os.path.expanduser("~/.config/anthropic/key")).read().strip()
import anthropic, importlib
world = importlib.import_module(os.environ.get("WORLD", "world"))

OUT = os.path.join(HERE, os.environ.get("OUT", "results.jsonl"))
BUDGET = float(os.environ.get("BUDGET", "99"))
THREADS = int(os.environ.get("THREADS", "6"))
PRICE = {"haiku": (0.10, 0.50, 0.01), "sonnet": (2.0, 10.0, 0.10), "opus": (4.0, 20.0, 0.20)}  # same table as EP057-EP068
TOK = ["input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"]
CAT = json.load(open(world.CAT))
TABLES = {t["name"]: t for t in CAT["tables"]}
QS = {q[0]: q[1] for q in world.QUESTIONS}
lock = threading.Lock()
spent = [0.0]

SYSTEM = ("You are a data analyst agent for Brightline Tools, a B2B tools distributor. The company's data warehouse is a SQLite database "
          "with a few hundred legacy tables; names are abbreviated and the meaning of tables and columns is in their comments. "
          "Today is 2026-12-01. Work on your own; nobody will answer questions. Answer the user's question by finding the right tables, "
          "checking your query with run_sql, and then calling final_answer with ONE SQLite query whose result is the answer.")
SYSTEM = getattr(world, "SYSTEM", SYSTEM)


# ---------------------------------------------------------------- schema text
def table_block(t, cols=None, note=""):
    cols = t["columns"] if cols is None else cols
    s = f"TABLE {t['name']} -- {t['comment']}\n" + "\n".join(f"  {c['name']} {c['type']} -- {c['comment']}" for c in cols)
    return s + (f"\n  {note}" if note else "")


FULL_SCHEMA = "\n\n".join(table_block(t) for t in CAT["tables"])


# ---------------------------------------------------------------- BM25 over the catalog
SYN = {"revenue": "net amount price qty", "sales": "amount price", "sold": "qty units", "units": "qty quantity", "margin": "cost price",
       "month": "date", "year": "date", "when": "date", "paid": "payment", "pay": "payment", "churned": "status", "active": "status",
       "open": "status", "returned": "status", "completed": "status", "manager": "employee", "staff": "employee", "people": "employee",
       "hired": "hire", "card": "method", "satisfaction": "csat", "zone": "region", "brand": "brand", "overdue": "due"}
MONTHS = set("january february march april may june july august september october november december q1 q2 q3 q4 2024 2025 2026".split())


def toks(s, query=False):
    s = s.lower().replace("_", " ")
    out = []
    for w in re.findall(r"[a-z0-9]+", s):
        out.append(w)
        if w in world.WORDS:
            out += re.findall(r"[a-z0-9]+", world.WORDS[w].lower())
        if query and w in SYN:
            out += SYN[w].split()
        if query and w in MONTHS:
            out.append("date")
    return [w for w in out if w not in STOP]


STOP = set("the a an of in on to for by and or is are was what which how many much do we our us give its it with at from per each all any see use this that".split())


class BM25:
    def __init__(self, docs):
        self.docs = [Counter(d) for d in docs]
        self.len = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.len) / len(self.len)
        df = Counter(w for d in self.docs for w in d)
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def score(self, q, i):
        d, L = self.docs[i], self.len[i]
        return sum(self.idf.get(w, 0) * d[w] * 2.2 / (d[w] + 1.2 * (0.25 + 0.75 * L / self.avg)) for w in set(q) if w in d)


NAMES = [t["name"] for t in CAT["tables"]]
TDOC = [toks(t["name"]) * 3 + toks(t["comment"]) * 2 + toks(" ".join(c["name"] + " " + c["comment"] for c in t["columns"])) for t in CAT["tables"]]
TBM = BM25(TDOC)
NEIGH = defaultdict(list)  # table -> [(other, join text)]
for t in CAT["tables"]:
    for fk in t["fks"]:
        if fk["ref"] in TABLES:
            j = f"{t['name']}.{fk['col']} = {fk['ref']}.{fk['ref_col']}"
            NEIGH[t["name"]].append((fk["ref"], j))
            NEIGH[fk["ref"]].append((t["name"], j))


def rank(query, allow):
    q = toks(query, query=True)
    sc = [(TBM.score(q, i), NAMES[i]) for i in range(len(NAMES)) if allow(NAMES[i])]
    return q, sorted([x for x in sc if x[0] > 0], reverse=True)


def search_plain(query):
    q, r = rank(query, lambda n: True)
    if not r:
        return "No matching tables."
    return "\n\n".join(table_block(TABLES[n]) for _, n in r[:5])


def search_map(query):
    q, r = rank(query, lambda n: not TABLES[n]["deprecated"])
    if not r:
        return "No matching tables."
    score = dict((n, s) for s, n in r)
    anchors = [n for _, n in r[:3]]
    extra, joins = [], []
    for a in anchors:
        for o, j in NEIGH[a]:
            if TABLES[o]["deprecated"]:
                continue
            if o in anchors:
                if j not in joins:
                    joins.append(j)
                continue
            if score.get(o, 0) > 0:
                extra.append((score[o], o, j))
    extra.sort(reverse=True)
    picked = anchors[:]
    for s, o, j in extra:
        if o not in picked and len(picked) < 7:
            picked.append(o)
        if o in picked and j not in joins:
            joins.append(j)
    qs = set(q)
    blocks = []
    for n in picked:
        t = TABLES[n]
        keys = {t["columns"][0]["name"]} | {f["col"] for f in t["fks"]} | {c["name"] for c in t["columns"] if c["name"].endswith(("_name", "_nm"))}
        for _, j in NEIGH[n]:
            for side in j.split(" = "):
                tb, cl = side.split(".")
                if tb == n:
                    keys.add(cl)
        ov = [(len(qs & set(toks(c["name"] + " " + c["comment"]))), i, c) for i, c in enumerate(t["columns"])]
        best = max([x[0] for x in ov if x[2]["name"] not in keys] or [0])
        top = {i for k, i, c in sorted([x for x in ov if x[0] >= max(1, best - 1) and x[2]["name"] not in keys], key=lambda x: (-x[0], x[1]))[:10]}
        cols = [c for k, i, c in ov if c["name"] in keys or i in top]
        hidden = len(t["columns"]) - len(cols)
        blocks.append(table_block(t, cols, f"({hidden} more columns not shown; search again with other words if you need them)" if hidden else ""))
    return "\n\n".join(blocks) + ("\n\nJOIN PATHS (certified):\n" + "\n".join("  " + j for j in joins) if joins else "")


# ---------------------------------------------------------------- tools
def ro():
    con = sqlite3.connect(f"file:{world.DB}?mode=ro", uri=True, check_same_thread=False)
    return con


def run_sql(sql, limit=30):
    con = ro()
    t0 = time.time()
    con.set_progress_handler(lambda: 1 if time.time() - t0 > 8 else 0, 20000)
    try:
        cur = con.execute(sql)
        rows = cur.fetchmany(limit + 1)
        cols = [d[0] for d in cur.description or []]
    except Exception as e:
        return f"ERROR: {e}", False, None
    finally:
        con.close()
    more = len(rows) > limit
    txt = "\t".join(cols) + "\n" + "\n".join("\t".join("NULL" if v is None else str(v) for v in r) for r in rows[:limit])
    return txt + (f"\n... (more rows; showing first {limit})" if more else "") + f"\n({min(len(rows), limit)}{'+' if more else ''} rows)", True, rows


T_SQL = {"name": "run_sql", "description": "Run a read-only SQLite query on the warehouse. Returns at most 30 rows.",
         "input_schema": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}}
T_FINAL = {"name": "final_answer", "description": "Submit your answer: ONE SQLite query whose result answers the question, plus a one-line answer.",
           "input_schema": {"type": "object", "properties": {"sql": {"type": "string"}, "answer": {"type": "string"}}, "required": ["sql", "answer"]}}
T_SCHEMAS = {"name": "list_schemas", "description": "List the warehouse's schemas (table-name prefixes) with descriptions.",
             "input_schema": {"type": "object", "properties": {}}}
T_TABLES = {"name": "list_tables", "description": "List the tables in one schema (prefix) with their table comments.",
            "input_schema": {"type": "object", "properties": {"schema": {"type": "string"}}, "required": ["schema"]}}
T_DESC = {"name": "describe_table", "description": "Show a table's columns, types and column comments.",
          "input_schema": {"type": "object", "properties": {"table": {"type": "string"}}, "required": ["table"]}}
T_SEARCH = {"name": "search_schema", "description": "Search the schema catalog in plain words (e.g. 'customer region status'). Returns matching tables with column comments.",
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}
T_MAP = dict(T_SEARCH, description="Search the semantic layer in plain words (e.g. 'order revenue by customer region'). Returns the relevant current tables, "
             "only the columns that match, and certified join paths between them.")
ARM_TOOLS = {"explore": [T_SCHEMAS, T_TABLES, T_DESC, T_SQL, T_FINAL], "full": [T_SQL, T_FINAL],
             "search": [T_SEARCH, T_SQL, T_FINAL], "map": [T_MAP, T_SQL, T_FINAL]}


def tool(arm, name, inp):
    if name == "run_sql":
        txt, ok, _ = run_sql(inp.get("sql", ""))
        return txt, ok
    if name == "list_schemas":
        return "\n".join(f"{k}: {v}" for k, v in CAT["schemas"].items()), True
    if name == "list_tables":
        s = str(inp.get("schema", "")).strip().rstrip("_").lower()
        ts = [t for t in CAT["tables"] if t["schema"] == s]
        return ("\n".join(f"{t['name']} -- {t['comment']}" for t in ts), True) if ts else (f"Unknown schema {s!r}", False)
    if name == "describe_table":
        t = TABLES.get(str(inp.get("table", "")).strip())
        return (table_block(t), True) if t else ("Unknown table", False)
    if name == "search_schema":
        return (search_map if arm == "map" else search_plain)(str(inp.get("query", ""))), True
    return f"Unknown tool {name}", False


# ---------------------------------------------------------------- scoring
def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def val_eq(a, b):
    fa, fb = num(a), num(b)
    if fa is not None and fb is not None:
        return abs(fa - fb) <= max(0.011, 0.005 * abs(fb))
    return str(a).strip().lower() == str(b).strip().lower()


def correct(rows, expected):
    if rows is None or len(rows) != len(expected):
        return False
    used = set()
    for er in expected:
        hit = None
        for i, r in enumerate(rows):
            if i in used:
                continue
            if all(any(val_eq(v, e) for v in r) for e in er):
                hit = i
                break
        if hit is None:
            return False
        used.add(hit)
    return True


def cost(t, model):
    pr = PRICE[next(x for x in PRICE if x in model)]
    return (t["input_tokens"] * pr[0] + t["output_tokens"] * pr[1] + t["cache_read_input_tokens"] * pr[2]
            + t["cache_creation_input_tokens"] * pr[0] * 1.25) / 1e6


def with_cache(messages):
    m = copy.deepcopy(messages)
    last = m[-1]
    if isinstance(last["content"], str):
        last["content"] = [{"type": "text", "text": last["content"]}]
    last["content"][-1]["cache_control"] = {"type": "ephemeral"}
    return m


def agent(model, arm, qid, rep, max_turns=25):
    client = anthropic.Anthropic(max_retries=8)
    system = [{"type": "text", "text": SYSTEM}]
    if arm == "full":
        system.append({"type": "text", "text": "FULL WAREHOUSE SCHEMA:\n\n" + FULL_SCHEMA})
    system[-1]["cache_control"] = {"type": "ephemeral"}
    messages = [{"role": "user", "content": QS[qid]}]
    tok = {k: 0 for k in TOK}
    calls, final, t0, stop = [], None, time.time(), "max_turns"
    for turn in range(max_turns):
        r = client.messages.create(model=model, max_tokens=8000, system=system, tools=ARM_TOOLS[arm], messages=with_cache(messages))
        for k in TOK:
            tok[k] += getattr(r.usage, k, 0) or 0
        uses = [b for b in r.content if b.type == "tool_use"]
        messages.append({"role": "assistant", "content": [b.model_dump(exclude_none=True) for b in r.content]})
        if not uses:
            stop = "no_tool"
            break
        results = []
        for u in uses:
            if u.name == "final_answer":
                final = u.input
                results.append({"type": "tool_result", "tool_use_id": u.id, "content": "Submitted."})
                calls.append({"turn": turn, "name": u.name, "input": u.input})
                continue
            txt, ok = tool(arm, u.name, u.input)
            calls.append({"turn": turn, "name": u.name, "input": u.input, "ok": ok, "out_chars": len(txt)})
            results.append({"type": "tool_result", "tool_use_id": u.id, "content": txt, **({} if ok else {"is_error": True})})
        if final is not None:
            stop = "final"
            break
        messages.append({"role": "user", "content": results})
    rows, ok_sql = None, False
    if final:
        txt, ok_sql, rows = run_sql(final.get("sql", ""), limit=1000)
    exp = CAT["answers"][qid]
    tables_used = sorted({n for n in NAMES if final and re.search(r"\b" + n + r"\b", final.get("sql", ""))})
    return {"world": world.__name__, "model": model, "arm": arm, "qid": qid, "rep": rep, "correct": correct(rows, exp), "answered": final is not None,
            "final_sql": final.get("sql") if final else None, "final_answer": final.get("answer") if final else None,
            "result": [list(r) for r in rows[:5]] if rows else None, "expected": exp, "tables_used": tables_used,
            "deprecated_used": [n for n in tables_used if TABLES[n]["deprecated"]],
            "n_calls": len([c for c in calls if c["name"] != "final_answer"]), "calls": calls, "turns": turn + 1, "stop": stop,
            "tokens": tok, "input_total": tok["input_tokens"] + tok["cache_creation_input_tokens"] + tok["cache_read_input_tokens"],
            "cost": round(cost(tok, model), 5), "wall_s": round(time.time() - t0, 1), "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def main():
    model, arms, reps = sys.argv[1], sys.argv[2].split(","), int(sys.argv[3])
    qids = sys.argv[4].split(",") if len(sys.argv) > 4 else list(QS)
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            d = json.loads(line); done.add((d["model"], d["arm"], d["qid"], d["rep"]))
    jobs = [(model, a, q, r) for a in arms for q in qids for r in range(reps) if (model, a, q, r) not in done]
    random.seed(69); random.shuffle(jobs)
    print(f"{len(jobs)} jobs", flush=True)

    def go(j):
        if spent[0] > BUDGET:
            return
        try:
            d = agent(*j)
        except Exception as e:
            print("ERR", j, repr(e)[:300], flush=True); return
        with lock:
            spent[0] += d["cost"]
            open(OUT, "a").write(json.dumps(d) + "\n")
            print(f"{d['arm']:8s} {d['qid']} r{d['rep']} ok={d['correct']} calls={d['n_calls']} in={d['input_total']} out={d['tokens']['output_tokens']} "
                  f"dep={d['deprecated_used']} ${d['cost']:.4f} total ${spent[0]:.3f}", flush=True)
    with ThreadPoolExecutor(THREADS) as ex:
        list(ex.map(go, jobs))
    print("RUNDONE", flush=True)


if __name__ == "__main__":
    main()
