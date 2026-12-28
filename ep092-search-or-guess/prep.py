"""EP092 prep: same SimpleQA sample as EP064 (seed 64, first 300), keep questions with an en.wikipedia.org source URL.
For each question build two contexts:
  search = Wikipedia search API with the question text -> top 3 pages -> 120-word passages -> BM25 top 4 passages (what a local RAG stack does)
  gold   = the question's own Wikipedia source page -> BM25 top 4 passages (best case: search found the right page)
Writes data/contexts.jsonl. Pages cached in data/pages/."""
import urllib.error, ast, csv, json, math, os, random, re, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "TokenwrightLab/1.0 (research script; contact via channel)"}
API = "https://en.wikipedia.org/w/api.php?"


def get(params):
    url = API + urllib.parse.urlencode({**params, "format": "json", "formatversion": 2})
    for i in range(8):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30))
        except Exception as e:
            print("retry", i, e, flush=True)
            time.sleep(5 + 10 * i)
    print("giveup", url, flush=True)
    return ""


class _H(__import__("html.parser").parser.HTMLParser):
    SKIP = {"style", "script", "sup", "math"}
    BLOCK = {"p", "li", "tr", "h1", "h2", "h3", "h4", "div", "br", "table", "dd", "dt", "caption"}
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0
    def handle_starttag(self, t, a):
        if t in self.SKIP: self.skip += 1
        if t in self.BLOCK: self.out.append("\n")
        if t in ("td", "th"): self.out.append(" | ")
    def handle_endtag(self, t):
        if t in self.SKIP and self.skip: self.skip -= 1
    def handle_data(self, d):
        if not self.skip: self.out.append(d)


def fetch(url):
    for i in range(12):
        time.sleep(2.5)
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404 or (e.code >= 500 and i >= 1):
                print('skip', e.code, url, flush=True)
                return ""
            print("retry", i, e, flush=True); time.sleep(30)
        except Exception as e:
            print("retry", i, e, flush=True); time.sleep(5 + 10 * i)
    print("giveup", url, flush=True)
    return ""


def page_text(title):
    fn = os.path.join(HERE, "data", "pages", re.sub(r"[^\w]+", "_", title)[:150] + ".json")
    if os.path.exists(fn):
        return json.load(open(fn))
    html = fetch("https://en.wikipedia.org/api/rest_v1/page/html/" + urllib.parse.quote(title.replace(" ", "_"), safe=""))
    m = re.search(r"<title>(.*?)</title>", html)
    h = _H(); h.feed(html)
    text = re.sub(r"[ \t]+", " ", "".join(h.out)); text = re.sub(r"\n\s*\n+", "\n", text).strip()
    text = text.split("\nReferences\n")[0]
    d = {"title": (__import__("html").unescape(m.group(1)) if m else title), "text": text}
    json.dump(d, open(fn, "w"))
    time.sleep(0.3)
    return d


def search(q, n=3):
    t = fetch("https://en.wikipedia.org/w/rest.php/v1/search/page?" + urllib.parse.urlencode({"q": q, "limit": n}))
    if not t:
        return []
    j = json.loads(t)
    return [h["title"] for h in j["pages"]]


TOK = re.compile(r"[a-z0-9]+")
STOP = set("the a an of in on at to for is was were be by with and or what which who whom when where how did does do from as that this it its his her their name year".split())


def toks(s):
    return [t for t in TOK.findall(s.lower()) if t not in STOP]


def passages(doc, words=120):
    w = doc["text"].split()
    return [f"[{doc['title']}] " + " ".join(w[i:i + words]) for i in range(0, len(w), words - 20)] if w else []


def bm25_top(q, ps, k=4):
    if not ps:
        return []
    qt = toks(q)
    docs = [toks(p) for p in ps]
    N = len(docs); avg = sum(map(len, docs)) / N
    df = {t: sum(1 for d in docs if t in d) for t in set(qt)}
    sc = []
    for i, d in enumerate(docs):
        s = 0
        for t in qt:
            f = d.count(t)
            if f:
                idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                s += idf * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * len(d) / avg))
        sc.append((s, i))
    return [ps[i] for s, i in sorted(sc, reverse=True)[:k]]


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def main():
    rows = list(csv.DictReader(open(os.path.join(HERE, "data", "simpleqa.csv"))))
    for i, r in enumerate(rows):
        r["qid"] = i
    random.Random(64).shuffle(rows)
    sample = rows[:300]
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    out = os.path.join(HERE, "data", "contexts.jsonl")
    done = {json.loads(l)["qid"] for l in open(out)} if os.path.exists(out) else set()
    kept = 0
    with open(out, "a") as f:
        for r in sample:
            urls = [u for u in ast.literal_eval(r["metadata"])["urls"] if "en.wikipedia.org/wiki/" in u]
            if not urls:
                continue
            kept += 1
            if kept > N:
                break
            if r["qid"] in done:
                continue
            gold_title = urllib.parse.unquote(urls[0].split("/wiki/")[1].split("#")[0]).replace("_", " ").split("\n")[0].strip()
            gdoc = page_text(gold_title)
            titles = search(r["problem"])
            sdocs = [page_text(t) for t in titles]
            sctx = bm25_top(r["problem"], sum((passages(d) for d in sdocs), []))
            gctx = bm25_top(r["problem"], passages(gdoc))
            a = norm(r["answer"])
            rec = dict(qid=r["qid"], problem=r["problem"], gold=r["answer"], topic=ast.literal_eval(r["metadata"])["topic"],
                       gold_title=gdoc["title"], search_titles=[d["title"] for d in sdocs],
                       search_hit=gdoc["title"] in [d["title"] for d in sdocs],
                       search_ctx=sctx, gold_ctx=gctx,
                       ans_in_search=bool(a) and a in norm(" ".join(sctx)), ans_in_gold=bool(a) and a in norm(" ".join(gctx)),
                       gold_page_chars=len(gdoc["text"]))
            f.write(json.dumps(rec) + "\n"); f.flush()
            print(kept, r["qid"], rec["search_hit"], rec["ans_in_search"], rec["ans_in_gold"], flush=True)


if __name__ == "__main__":
    main()
