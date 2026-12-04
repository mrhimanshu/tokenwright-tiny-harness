"""Generate tasks/t7_logs: a 60,000-line access log + questions graded by sha256 of the canonical answer."""
import hashlib, json, math, os, random, sys
OUT = sys.argv[1]
rnd = random.Random(46)
os.makedirs(f"{OUT}/tests", exist_ok=True)
ips = [f"10.{rnd.randint(0,9)}.{rnd.randint(0,255)}.{rnd.randint(1,254)}" for _ in range(400)]
paths = ["/api/orders", "/api/users", "/api/search", "/static/app.js", "/", "/login", "/api/cart", "/healthz"]
import datetime as dt
t0 = dt.datetime(2026, 11, 30, 20, 0, 0, tzinfo=dt.timezone.utc)
lines, recs = [], []
sess = [f"s{rnd.randint(100000,999999)}" for _ in range(3000)]
t = t0
for i in range(60000):
    t += dt.timedelta(milliseconds=rnd.randint(200, 5800))
    ip = rnd.choice(ips[:40]) if rnd.random() < 0.3 else rnd.choice(ips)
    p = rnd.choice(paths)
    st = rnd.choices([200, 201, 304, 404, 500, 502, 503], [70, 5, 8, 7, 4, 3, 3])[0]
    lat = int(rnd.lognormvariate(4.3, 0.8))
    s = f"s{(i // 500) * 37 + rnd.randint(0, 40):06d}"  # sessions live ~25 min, ids overlap neighbours
    # latency written as "123ms" or "0.123s"; timestamp UTC ISO or with +01:00 offset
    lat_s = f"{lat}ms" if rnd.random() < 0.7 else f"{lat/1000:.3f}s"
    if rnd.random() < 0.25:
        ts = (t.astimezone(dt.timezone(dt.timedelta(hours=1)))).isoformat(timespec="seconds")
    else:
        ts = t.isoformat(timespec="seconds").replace("+00:00", "Z")
    line = f'{ts} {ip} "GET {p}" {st} {lat_s} sid={s}'
    if rnd.random() < 0.004:
        line = line[: rnd.randint(5, 30)]  # truncated garbage line
    else:
        recs.append((t, ip, p, st, lat, s))
    lines.append(line)
open(f"{OUT}/access.log", "w").write("\n".join(lines) + "\n")
from collections import Counter, defaultdict
c = Counter(r[1] for r in recs if r[3] >= 500)
top = [ip for ip, _ in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
api = sorted(r[4] for r in recs if r[2].startswith("/api/") and r[3] < 500)
p95 = api[math.ceil(0.95 * len(api)) - 1]
days = defaultdict(set)
for r in recs:
    days[r[5]].add(r[0].date())
cross = sum(1 for v in days.values() if len(v) >= 2)
ans = {"top_5xx_ips": top, "p95_api_ms": p95, "multi_day_sessions": cross}
h = lambda v: hashlib.sha256(json.dumps(v).encode()).hexdigest()
open(f"{OUT}/README.md", "w").write("""# logs
`access.log` is a web server log: `<timestamp> <ip> "GET <path>" <status> <latency> sid=<session>`.
Timestamps are ISO 8601 (Z or an offset). Latency is written either in ms (`123ms`) or seconds (`0.123s`).
A few lines are truncated garbage: skip them.

Write `answer.json` with exactly these keys:
- `top_5xx_ips`: the 3 IPs with the most responses with status >= 500, most first (ties: lower IP string first).
- `p95_api_ms`: the nearest-rank 95th percentile latency, in whole ms, of requests whose path starts with `/api/` and status < 500.
- `multi_day_sessions`: how many session ids have requests on 2 or more different UTC calendar dates.

`python3 run_tests.py` checks it.
""")
open(f"{OUT}/tests/__init__.py", "w").write("")
open(f"{OUT}/tests/test_main.py", "w").write(f'''import hashlib, json
H = {json.dumps({k: h(v) for k, v in ans.items()}, indent=1)}


def _a():
    return json.load(open("answer.json"))


def _h(v):
    return hashlib.sha256(json.dumps(v).encode()).hexdigest()


def test_top_5xx_ips():
    assert _h(_a()["top_5xx_ips"]) == H["top_5xx_ips"]


def test_p95_api_ms():
    assert _h(_a()["p95_api_ms"]) == H["p95_api_ms"]


def test_multi_day_sessions():
    assert _h(_a()["multi_day_sessions"]) == H["multi_day_sessions"]
''')
json.dump(ans, open(sys.argv[2], "w"))
print(ans, len(lines))
