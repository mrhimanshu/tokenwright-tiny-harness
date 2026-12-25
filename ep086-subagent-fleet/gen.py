"""Generate the 'harbor' monorepo (fictional logistics platform) + 10 exploration questions with known answers.
Every answer needs several hops across files; each question has a decoy (legacy copy, overridden default, unrouted caller...).
usage: python gen.py  -> writes repo/ and questions.json"""
import json, os, random, shutil, textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "repo")
rng = random.Random(86)
shutil.rmtree(R, ignore_errors=True)


def w(path, text):
    p = os.path.join(R, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(textwrap.dedent(text).lstrip("\n"))


SERVICES = ["billing", "shipping", "auth", "notify", "inventory", "reports", "tenants", "search", "pricing",
            "returns", "warehouse", "audit", "webhooks", "scheduler", "catalog"]
NOUNS = ["order", "parcel", "invoice", "label", "route", "batch", "manifest", "carrier", "slot", "rule", "ticket", "quote"]
VERBS = ["load", "build", "check", "merge", "split", "score", "format", "resolve", "sync", "group", "flag", "trim"]

# ---------------------------------------------------------------- common package
w("harbor/__init__.py", '"""harbor: logistics platform monorepo."""\n')
w("harbor/common/__init__.py", "")
w("harbor/common/settings.py", '''
    """Layered settings: config/defaults.json, then config/env/<HARBOR_ENV>.json, then per-service overrides
    registered with register_override(). Later layers win."""
    import json, os

    _ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    _OVERRIDES = []


    def env():
        return os.environ.get("HARBOR_ENV", "dev")


    def register_override(fn):
        """fn(settings_dict, env_name) mutates settings in place. Applied after the env file, in registration order."""
        _OVERRIDES.append(fn)
        return fn


    def load(env_name=None):
        env_name = env_name or env()
        s = json.load(open(os.path.join(_ROOT, "config", "defaults.json")))
        p = os.path.join(_ROOT, "config", "env", env_name + ".json")
        if os.path.exists(p):
            s.update(json.load(open(p)))
        for fn in _OVERRIDES:
            fn(s, env_name)
        return s
''')
w("harbor/common/db.py", '''
    import os

    DEFAULT_POOL = 5


    def pool_size(env_key="DB_POOL_SIZE"):
        """Generic pool size: reads env_key, falls back to DEFAULT_POOL."""
        return int(os.environ.get(env_key, DEFAULT_POOL))


    class Table:
        def __init__(self, name):
            self.name = name

        def __repr__(self):
            return f"Table({self.name!r})"
''')
w("harbor/common/retry.py", '''
    import time


    def with_retries(fn, attempts=3, delay=0.0):
        """Call fn up to `attempts` times in total (first try included)."""
        def wrapped(*a, **k):
            last = None
            for i in range(attempts):
                try:
                    return fn(*a, **k)
                except Exception as e:  # noqa
                    last = e
                    time.sleep(delay)
            raise last
        return wrapped
''')
w("harbor/common/web.py", '''
    """Tiny route registry used by every service."""
    ROUTES = {}


    def route(path, methods=("GET",)):
        def deco(fn):
            ROUTES[path] = fn
            fn.__route__ = path
            return fn
        return deco
''')
w("harbor/auth/roles.py", '''
    """Role groups. A route decorated with requires_role(GROUP) accepts any role in the group."""
    ADMIN = "admin"
    OPS = "ops"
    SUPPORT = "support"
    VIEWER = "viewer"

    STAFF = [ADMIN, OPS]
    HELPDESK = [SUPPORT, VIEWER]
    ELEVATED = STAFF + [SUPPORT]
    EVERYONE = [ADMIN, OPS, SUPPORT, VIEWER]
''')
w("harbor/auth/guard.py", '''
    def requires_role(role_or_group):
        roles = [role_or_group] if isinstance(role_or_group, str) else list(role_or_group)

        def deco(fn):
            fn.__roles__ = roles
            return fn
        return deco
''')

# ---------------------------------------------------------------- filler modules (lots of plausible code)
def filler(svc, i):
    n1, n2 = rng.sample(NOUNS, 2)
    v1, v2, v3 = rng.sample(VERBS, 3)
    k = rng.randint(2, 9)
    return f'''
    """{svc}: helpers for {n1} and {n2} handling."""
    from harbor.common import settings

    MAX_{n1.upper()}S = {rng.randint(10, 900)}


    def {v1}_{n1}(items, limit=MAX_{n1.upper()}S):
        out = []
        for it in items[:limit]:
            if it.get("{n2}_id"):
                out.append(dict(it, {n1}_state="{v1}ed"))
        return out


    def {v2}_{n2}s(rows, key="{n1}_id"):
        groups = {{}}
        for r in rows:
            groups.setdefault(r.get(key), []).append(r)
        return {{k: len(v) for k, v in groups.items() if len(v) >= {k}}}


    def {v3}_{n1}_{n2}(a, b):
        cfg = settings.load()
        weight = cfg.get("{svc}.{n1}_weight", {rng.randint(1, 5)})
        return round(a * weight + b / {k}, 2)
'''


for svc in SERVICES:
    w(f"harbor/{svc}/__init__.py", f'"""harbor.{svc} service."""\n')
    for i in range(rng.randint(6, 9)):
        w(f"harbor/{svc}/{rng.choice(NOUNS)}_{rng.choice(VERBS)}_{i}.py", filler(svc, i))
    w(f"legacy/{svc}/README.md", f"# legacy {svc}\nOld implementation kept for the 2025 migration. Not imported anywhere.\n")

# ---------------------------------------------------------------- routes for every service (Q3 counts admin access)
ROLE_CHOICES = ['"admin"', "ADMIN", "STAFF", "ELEVATED", "EVERYONE", "HELPDESK", '"ops"', '"viewer"', "SUPPORT", None]
admin_ok = {'"admin"', "ADMIN", "STAFF", "ELEVATED", "EVERYONE"}
admin_routes = 0
all_routes = 0
for svc in SERVICES:
    lines = ["from harbor.common.web import route", "from harbor.auth.guard import requires_role",
             "from harbor.auth.roles import ADMIN, SUPPORT, STAFF, ELEVATED, EVERYONE, HELPDESK", "", ""]
    for j in range(rng.randint(3, 6)):
        noun, verb = rng.choice(NOUNS), rng.choice(VERBS)
        role = rng.choice(ROLE_CHOICES)
        path = f"/{svc}/{noun}s/{verb}{j}"
        if role:
            lines.append(f'@route("{path}", methods=("POST",))\n@requires_role({role})\ndef {verb}_{noun}_{j}(req):\n    return {{"ok": True}}\n\n')
        else:
            lines.append(f'@route("{path}")\ndef {verb}_{noun}_{j}(req):\n    return {{"ok": True}}\n\n')
        all_routes += 1
        admin_routes += role in admin_ok
    # a commented-out admin route (decoy)
    lines.append(f'# @route("/{svc}/debug/dump", methods=("POST",))\n# @requires_role(ADMIN)\n# def debug_dump(req):\n#     ...\n')
    w(f"harbor/{svc}/api.py", "\n".join(lines))

# ---------------------------------------------------------------- config
defaults = {"carrier.timeout": 10, "notify.sms_attempts": 3, "flags.smart_routing": False, "billing.fx_margin_bp": 120,
            "reports.page_size": 50, "inventory.sync_interval_s": 600}
for svc in SERVICES:
    defaults[f"{svc}.log_level"] = "INFO"
w("config/defaults.json", json.dumps(defaults, indent=2) + "\n")
w("config/env/dev.json", json.dumps({"carrier.timeout": 30, "flags.smart_routing": True}, indent=2) + "\n")
w("config/env/staging.json", json.dumps({"carrier.timeout": 20, "flags.smart_routing": True, "notify.sms_attempts": 4}, indent=2) + "\n")
w("config/env/prod.json", json.dumps({"carrier.timeout": 12, "notify.sms_attempts": 5, "flags.smart_routing": True,
                                      "billing.fx_margin_bp": 95}, indent=2) + "\n")

Q = []

# ---- Q1 carrier timeout in prod: prod.json 12, override in shipping/overrides.py (prod & not eu) -> 12 - 4 = 8? keep: x scale 1.5
w("harbor/shipping/constants.py", '''
    TIMEOUT_SCALE = 1.5          # carriers are slow at peak; applied on top of the configured timeout
    DEFAULT_CARRIER = "parcelnet"
''')
w("harbor/shipping/overrides.py", '''
    from harbor.common import settings


    @settings.register_override
    def _prod_carrier(s, env_name):
        # Incident 2291: parcelnet hangs; cap the configured timeout in production.
        if env_name == "prod":
            s["carrier.timeout"] = min(s["carrier.timeout"], 8)
''')
w("harbor/shipping/carrier.py", '''
    from harbor.common import settings
    from harbor.shipping import overrides  # noqa: F401  (registers the prod override)
    from harbor.shipping.constants import TIMEOUT_SCALE


    class CarrierClient:
        def __init__(self, env_name=None):
            cfg = settings.load(env_name)
            self.timeout = cfg.get("carrier.timeout", 30) * TIMEOUT_SCALE

        def book(self, parcel):
            return {"parcel": parcel, "timeout": self.timeout}
''')
w("legacy/shipping/carrier.py", '''
    # DEPRECATED (2025): old client, not imported.
    TIMEOUT = 45


    class CarrierClient:
        timeout = TIMEOUT
''')
Q.append(dict(id="q1_timeout", q="In production (HARBOR_ENV=prod), what HTTP timeout in seconds does the shipping service's CarrierClient actually use? Answer with a number.",
              answer=12.0, kind="abs", tol=0.01, trap="prod.json says 12, a prod override caps it at 8, then x1.5 = 12; legacy says 45; naive answers 12 (raw prod.json) are right by coincidence? no",
              ))
# make the coincidence impossible: prod.json 12 -> capped 8 -> *1.5 = 12 equals raw. change prod value
pj = json.load(open(os.path.join(R, "config/env/prod.json"))); pj["carrier.timeout"] = 14
w("config/env/prod.json", json.dumps(pj, indent=2) + "\n")
Q[-1]["trap"] = "prod.json 14 -> prod override caps at 8 -> x TIMEOUT_SCALE 1.5 = 12. Decoys: 14, 21, 8, legacy 45."

# ---- Q2 which route triggers purge_cold_storage
w("harbor/warehouse/storage.py", '''
    def purge_cold_storage(bin_ids, dry_run=False):
        """Irreversibly empties cold-storage bins."""
        return {"purged": [] if dry_run else list(bin_ids)}
''')
w("harbor/warehouse/maintenance.py", '''
    from harbor.warehouse.storage import purge_cold_storage


    def nightly_compaction(bins):
        stale = [b for b in bins if b.get("age_days", 0) > 400]
        return _finalize(stale)


    def _finalize(stale):
        return purge_cold_storage([b["id"] for b in stale])


    def preview_purge(bins):
        # dry run only; never deletes
        return purge_cold_storage([b["id"] for b in bins], dry_run=True)
''')
w("harbor/scheduler/jobs.py", '''
    from harbor.warehouse import maintenance


    def run_compaction_job(payload):
        return maintenance.nightly_compaction(payload.get("bins", []))
''')
w("harbor/scheduler/api_jobs.py", '''
    from harbor.common.web import route
    from harbor.auth.guard import requires_role
    from harbor.scheduler.jobs import run_compaction_job


    @route("/scheduler/jobs/trigger-compaction", methods=("POST",))
    @requires_role("ops")
    def trigger_compaction(req):
        return run_compaction_job(req.json)
''')
w("harbor/warehouse/api_tools.py", '''
    from harbor.common.web import route
    from harbor.warehouse.maintenance import preview_purge


    @route("/warehouse/tools/purge-preview")
    def purge_preview(req):
        return preview_purge(req.json.get("bins", []))
''')
w("legacy/warehouse/admin_views.py", '''
    # DEPRECATED: old Flask admin, not imported.
    from harbor.warehouse.storage import purge_cold_storage

    # @app.route("/admin/warehouse/purge")
    def purge_view(req):
        return purge_cold_storage(req.args["bins"])
''')
Q.append(dict(id="q2_route", q="Which HTTP route path (as registered with @route) can actually cause cold-storage bins to be purged for real (not a dry run)? Answer with the path only.",
              answer="/scheduler/jobs/trigger-compaction", kind="str", tol=0,
              trap="route -> run_compaction_job -> nightly_compaction -> _finalize -> purge. Decoys: /warehouse/tools/purge-preview (dry run), legacy /admin/warehouse/purge."))

# ---- Q3 admin-accessible routes
Q.append(dict(id="q3_admin", q="Across all harbor services, how many registered routes (live code, not comments, not legacy/) can a user with ONLY the 'admin' role call? Count routes guarded by requires_role with 'admin' directly or with a role group that contains admin; do not count unguarded routes. Answer with a number.",
              answer=None, kind="exact", tol=0, trap="role groups STAFF/ELEVATED/EVERYONE include admin; commented-out debug routes; scheduler/api_jobs.py has an ops-only route."))
# api_jobs adds one ops route (not admin). count admin routes in api.py only:
Q[-1]["answer"] = float(admin_routes)

# ---- Q4 unit tests: one buggy function
w("harbor/pricing/money.py", '''
    def to_cents(amount_str):
        """'12.34' -> 1234"""
        whole, _, frac = amount_str.partition(".")
        frac = (frac + "00")[:2]
        return int(whole) * 100 + int(frac)


    def apply_margin(cents, margin_bp):
        """Add a margin given in basis points, rounding half up."""
        return (cents * (10000 + margin_bp) + 5000) // 10000


    def split_evenly(cents, parts):
        """Split cents into `parts` integers that add up exactly; larger shares first."""
        base, extra = divmod(cents, parts)
        return [base + 1 if i < extra else base for i in range(parts)]
''')
w("harbor/pricing/fx.py", '''
    from harbor.pricing.money import apply_margin

    RATES = {"EUR": 0.92, "GBP": 0.79, "NOK": 10.6}


    def convert(cents_usd, ccy, margin_bp=120):
        return apply_margin(round(cents_usd * RATES[ccy]), margin_bp)
''')
w("harbor/pricing/tax.py", '''
    VAT = {"DE": 19, "FR": 20, "GB": 20, "NO": 25, "SE": 25}


    def vat_cents(net_cents, country):
        rate = VAT.get(country, 0)
        return net_cents * rate // 100          # truncates: finance wants half-up rounding
''')
w("tests/__init__.py", "")
w("tests/test_pricing.py", '''
    import unittest
    from harbor.pricing.money import to_cents, apply_margin, split_evenly
    from harbor.pricing.fx import convert
    from harbor.pricing.tax import vat_cents


    class Money(unittest.TestCase):
        def test_to_cents(self):
            self.assertEqual(to_cents("12.34"), 1234)
            self.assertEqual(to_cents("7.5"), 750)

        def test_margin(self):
            self.assertEqual(apply_margin(1000, 120), 1012)

        def test_split(self):
            self.assertEqual(split_evenly(100, 3), [34, 33, 33])


    class Tax(unittest.TestCase):
        def test_vat_round_half_up(self):
            self.assertEqual(vat_cents(1999, "NO"), 500)     # 499.75 -> 500

        def test_vat_simple(self):
            self.assertEqual(vat_cents(1000, "DE"), 190)

        def test_vat_gb(self):
            self.assertEqual(vat_cents(1234, "GB"), 247)     # 246.8 -> 247


    class Fx(unittest.TestCase):
        def test_convert(self):
            self.assertEqual(convert(1000, "EUR"), 931)
''')
w("tests/test_shipping.py", '''
    import unittest
    from harbor.shipping.carrier import CarrierClient


    class Carrier(unittest.TestCase):
        def test_book(self):
            self.assertIn("timeout", CarrierClient("dev").book("p1"))
''')
Q.append(dict(id="q4_tests", q="Run the unit tests in tests/ (python -m unittest discover -s tests -t .). Exactly one source function is responsible for every failure. Answer with that function's name only.",
              answer="vat_cents", kind="str", tol=0, trap="2 failing tax tests; fx/apply_margin look suspicious but pass."))

# ---- Q5 fee computation
w("harbor/billing/regions.csv", "code,zone,surcharge_cents\nDE,eu,0\nFR,eu,0\nGB,uk,150\nNO,nordic,320\nSE,nordic,180\nUS,na,0\n")
w("harbor/billing/fees.py", '''
    import csv, os
    from harbor.billing.rules import EXPRESS_MULTIPLIER, small_order_fee

    _HERE = os.path.dirname(os.path.abspath(__file__))


    def _surcharge(code):
        with open(os.path.join(_HERE, "regions.csv")) as f:
            for row in csv.DictReader(f):
                if row["code"] == code:
                    return int(row["surcharge_cents"])
        return 0


    def shipping_fee(order_cents, region, express=False):
        base = 499 + _surcharge(region) + small_order_fee(order_cents)
        if express:
            base = int(base * EXPRESS_MULTIPLIER)
        return base
''')
w("harbor/billing/rules.py", '''
    EXPRESS_MULTIPLIER = 1.75
    SMALL_ORDER_LIMIT = 2500      # orders below this pay the small-order fee


    def small_order_fee(order_cents):
        return 199 if order_cents < SMALL_ORDER_LIMIT else 0
''')
w("legacy/billing/fees.py", '''
    # DEPRECATED flat-rate fees (2024)
    def shipping_fee(order_cents, region, express=False):
        return 899 if express else 499
''')
fee = int((499 + 320 + 199) * 1.75)
Q.append(dict(id="q5_fee", q="Using harbor's live billing code, what shipping fee in cents is charged for an order of 1999 cents to region NO with express shipping? Answer with a number.",
              answer=float(fee), kind="exact", tol=0, trap="surcharge from regions.csv 320, small-order fee 199, x1.75 truncated = 1781; legacy 899."))

# ---- Q6 feature flag per tenant
w("harbor/tenants/tenants.json", json.dumps({"acme": {"plan": "basic", "region": "DE"}, "globex": {"plan": "pro", "region": "US"},
                                              "initech": {"plan": "pro", "region": "GB"}, "umbrella": {"plan": "basic", "region": "SE"}}, indent=2) + "\n")
w("harbor/tenants/flag_overrides.json", json.dumps({"globex": {"smart_routing": False}, "acme": {"smart_routing": True}}, indent=2) + "\n")
w("harbor/tenants/flags.py", '''
    import json, os
    from harbor.common import settings
    from harbor.tenants.killswitch import blocked

    _HERE = os.path.dirname(os.path.abspath(__file__))


    def enabled(flag, tenant, env_name=None):
        env_name = env_name or settings.env()
        if blocked(flag, tenant, env_name):
            return False
        over = json.load(open(os.path.join(_HERE, "flag_overrides.json"))).get(tenant, {})
        if flag in over:
            return bool(over[flag])
        return bool(settings.load(env_name).get("flags." + flag, False))
''')
w("harbor/tenants/killswitch.py", '''
    import json, os

    _HERE = os.path.dirname(os.path.abspath(__file__))
    # Ticket OPS-77: smart routing overloads the staging solver for basic-plan tenants.
    _RULES = [("smart_routing", "staging", "basic")]


    def blocked(flag, tenant, env_name):
        plan = json.load(open(os.path.join(_HERE, "tenants.json")))[tenant]["plan"]
        return any(f == flag and e == env_name and p == plan for f, e, p in _RULES)
''')
Q.append(dict(id="q6_flag", q="Is the smart_routing feature flag enabled for tenant acme in staging (HARBOR_ENV=staging), according to harbor.tenants.flags.enabled? Answer yes or no.",
              answer="no", kind="str", tol=0, trap="staging.json true + acme override true, but killswitch blocks basic plan in staging."))

# ---- Q7 SMS attempts in prod
w("harbor/notify/sms.py", '''
    from harbor.common import settings
    from harbor.common.retry import with_retries
    from harbor.notify.gateway import post_sms


    def make_sender(env_name=None):
        cfg = settings.load(env_name)
        return with_retries(post_sms, attempts=cfg.get("notify.sms_attempts", 2))
''')
w("harbor/notify/gateway.py", '''
    from harbor.common.retry import with_retries


    def _raw_post(number, text):
        raise ConnectionError("gateway down")


    # the gateway client already retries each post twice in total
    post_sms = with_retries(_raw_post, attempts=2)
''')
w("legacy/notify/sms.py", "# DEPRECATED\nATTEMPTS = 3\n")
Q.append(dict(id="q7_sms", q="In production (HARBOR_ENV=prod), if the SMS gateway is down, how many times in total is the raw gateway post function (_raw_post) called for one message before harbor gives up? Answer with a number.",
              answer=10.0, kind="exact", tol=0, trap="prod.json sms_attempts 5 x inner gateway retry 2 = 10. Decoys 5, 3, 6, 2."))

# ---- Q8 env var name for reports pool
w("harbor/reports/__init__.py", '"""harbor.reports service."""\nSERVICE_PREFIX = "RPT"\n')
w("harbor/reports/naming.py", '''
    from harbor.reports import SERVICE_PREFIX


    def env_key(kind):
        return f"HARBOR_{SERVICE_PREFIX}_{kind.upper()}"
''')
w("harbor/reports/db.py", '''
    from harbor.common.db import pool_size
    from harbor.reports.naming import env_key

    POOL_ENV_KEY = env_key("db_pool")


    def reports_pool():
        return pool_size(POOL_ENV_KEY)
''')
Q.append(dict(id="q8_envvar", q="Which environment variable name, if set, changes the database pool size used by the reports service (harbor.reports.db.reports_pool)? Answer with the exact variable name.",
              answer="HARBOR_RPT_DB_POOL", kind="str", tol=0, trap="built from SERVICE_PREFIX in __init__ via naming.env_key; decoy DB_POOL_SIZE default."))

# ---- Q9 tables written by inventory
w("harbor/inventory/tables.py", '''
    from harbor.common.db import Table

    STOCK = Table("inv_stock")
    MOVES = Table("inv_moves")
    RESERVATIONS = Table("inv_reservations")
    SNAPSHOTS = Table("inv_snapshots")
    SUPPLIERS = Table("inv_suppliers")
    AUDIT = Table("audit_events")
''')
w("harbor/inventory/repo.py", '''
    from harbor.inventory.tables import STOCK, MOVES, RESERVATIONS, SNAPSHOTS, SUPPLIERS


    class Repo:
        def __init__(self, db):
            self.db = db

        def _write(self, table, row):
            self.db.insert(table.name, row)

        def _read(self, table, **where):
            return self.db.select(table.name, where)

        def adjust(self, sku, delta):
            self._write(STOCK, {"sku": sku, "delta": delta})
            self._write(MOVES, {"sku": sku, "delta": delta})

        def reserve(self, sku, qty):
            self._write(RESERVATIONS, {"sku": sku, "qty": qty})

        def supplier(self, sid):
            return self._read(SUPPLIERS, id=sid)

        def snapshot_view(self):
            return self._read(SNAPSHOTS)

        # def snapshot(self):
        #     self._write(SNAPSHOTS, {...})   # disabled in 2026-03, see INV-12
''')
w("harbor/inventory/audit_hook.py", '''
    from harbor.inventory.tables import AUDIT


    def record(db, event):
        db.insert(AUDIT.name, {"event": event})
''')
Q.append(dict(id="q9_tables", q="List every database table name (the actual table name strings) that live code in the harbor.inventory package writes to (inserts into). Answer as a comma-separated list.",
              answer=["inv_stock", "inv_moves", "inv_reservations", "audit_events"], kind="set", tol=0,
              trap="snapshot write is commented out; suppliers/snapshots read-only; audit_hook writes audit_events directly."))

# ---- Q10 crash location
w("harbor/reports/cli.py", '''
    import sys
    from harbor.reports.monthly import monthly_report


    def main(argv):
        if argv[:1] == ["monthly"]:
            month = argv[argv.index("--month") + 1]
            print(monthly_report(month))
            return 0
        print("usage: cli monthly --month YYYY-MM")
        return 2


    if __name__ == "__main__":
        sys.exit(main(sys.argv[1:]))
''')
w("harbor/reports/monthly.py", '''
    from harbor.reports.periods import month_bounds
    from harbor.reports.rollup import rollup


    def monthly_report(month):
        start, end = month_bounds(month)
        return rollup(start, end)
''')
w("harbor/reports/periods.py", '''
    import datetime as dt


    def month_bounds(month):
        y, m = map(int, month.split("-"))
        start = dt.date(y, m, 1)
        end = dt.date(y + (m == 12), m % 12 + 1, 1)
        return start, end
''')
w("harbor/reports/rollup.py", '''
    from harbor.reports.fiscal import fiscal_week


    def rollup(start, end):
        weeks = {}
        d = start
        while d < end:
            weeks.setdefault(fiscal_week(d), 0)
            weeks[fiscal_week(d)] += 1
            d = d.fromordinal(d.toordinal() + 1)
        return weeks
''')
w("harbor/reports/fiscal.py", '''
    FISCAL_START_MONTH = 2   # fiscal year starts in February


    def fiscal_week(d):
        """Week number within the fiscal year (1-based)."""
        offsets = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
        day_of_fiscal = offsets[d.month - FISCAL_START_MONTH] + d.day
        if d.month < FISCAL_START_MONTH:
            day_of_fiscal += 365
        week = day_of_fiscal // 7 + 1
        return WEEK_LABELS[week]


    WEEK_LABELS = {i: f"FW{i:02d}" for i in range(1, 53)}
''')
Q.append(dict(id="q10_crash", q="The command `python -m harbor.reports.cli monthly --month 2027-01` crashes. Which source file raises the exception (give the path relative to the repo root) and which exception type is it? Answer as 'path, ExceptionType'.",
              answer=None, kind="crash", tol=0, trap="crash deep in fiscal.py (KeyError for week 53); cli/monthly/rollup look fine."))

# compute q10 answer by running it
import subprocess
p = subprocess.run(["python3", "-m", "harbor.reports.cli", "monthly", "--month", "2027-01"], cwd=R, capture_output=True, text=True)
last = [l for l in p.stderr.strip().splitlines()]
files = [l.split('"')[1] for l in last if l.strip().startswith("File ")]
exc = last[-1].split(":")[0]
Q[-1]["answer"] = [os.path.relpath(files[-1], R), exc]
print("q10 ->", Q[-1]["answer"])

# ================================================================ HARD TIER: repo-wide audits
EXTRA = ["carriers_dhl", "carriers_ups", "geo", "fx_feed", "loyalty", "claims", "customs", "fleet", "drivers", "docks",
         "labels", "invoicing", "payouts", "disputes", "promos", "routing", "telemetry", "feedback", "exports", "imports",
         "sla", "forecast", "pickups", "lockers", "partners"]
for svc in EXTRA:
    w(f"harbor/{svc}/__init__.py", f'"""harbor.{svc} service."""\n')
    for i in range(rng.randint(6, 10)):
        w(f"harbor/{svc}/{rng.choice(NOUNS)}_{rng.choice(VERBS)}_{i}.py", filler(svc, i))
ALL = SERVICES + EXTRA

w("docs/CONVENTIONS.md", '''
    # harbor conventions
    1. All outbound HTTP calls in harbor/ must go through `harbor.common.http.fetch` and pass an explicit
       timeout in seconds (`timeout=None` or a missing timeout means "wait forever" and is not allowed).
       Direct use of requests, urllib, http.client or sockets is not allowed. legacy/ and tests/ are exempt.
    2. Read settings with `cfg.get(key, default)` unless the key is guaranteed by config/defaults.json:
       `cfg[key]` raises KeyError in any environment whose files don't define the key.
    3. Every state change that staff can trigger must be recorded with `harbor.audit.log.write_event`.
''')
w("harbor/common/http.py", '''
    import json, urllib.request


    def fetch(url, method="GET", timeout=None, json_body=None, headers=None):
        """The one HTTP client. timeout is in seconds; None waits forever (not allowed by CONVENTIONS.md)."""
        data = json.dumps(json_body).encode() if json_body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as r:   # the only allowed urlopen
            return r.read()
''')

# ---- A1: HTTP rule violations
http_ok, http_bad = [], []


def http_file(path, body, bad):
    w(path, body)
    (http_bad if bad else http_ok).append(path)


GOOD_TEMPL = [
    ('from harbor.common.http import fetch\n\nBASE = "https://api.{svc}.example"\n\n\ndef pull_{n}(ref):\n    return fetch(f"{{BASE}}/{n}s/{{ref}}", timeout={t})\n', None),
    ('from harbor.common.http import fetch as http_get\nfrom harbor.{svc}.consts_{n} import TIMEOUT_S\n\n\ndef status_{n}(ref):\n    """Unlike the old requests.get(...) version, this goes through fetch."""\n    return http_get("https://status.example/" + ref, timeout=TIMEOUT_S)\n', "consts"),
    ('from harbor.common import settings\nfrom harbor.common.http import fetch\n\n\ndef push_{n}(payload):\n    cfg = settings.load()\n    return fetch("https://hooks.example/{svc}", method="POST", json_body=payload, timeout=cfg.get("{svc}.http_timeout", {t}))\n', None),
]
for svc in rng.sample(ALL, 26):
    n = rng.choice(NOUNS)
    tpl, extra = rng.choice(GOOD_TEMPL)
    if extra == "consts":
        w(f"harbor/{svc}/consts_{n}.py", f"TIMEOUT_S = {rng.randint(3, 15)}\n")
    http_file(f"harbor/{svc}/remote_{n}.py", tpl.format(svc=svc, n=n, t=rng.randint(2, 12)), False)

http_file("harbor/carriers_dhl/client.py", '''import requests as rq

BASE = "https://api.dhl.example/v2"


def create_shipment(body):
    r = rq.post(BASE + "/shipments", json=body, timeout=10)
    return r.json()
''', True)
http_file("harbor/geo/lookup.py", '''from urllib.request import urlopen
import json


def geocode(postcode):
    with urlopen("https://geo.example/pc/" + postcode, timeout=5) as r:
        return json.load(r)
''', True)
http_file("harbor/webhooks/deliver.py", '''from harbor.common.http import fetch


def deliver(url, body, secret):
    headers = {"X-Signature": secret}
    return fetch(url, method="POST", json_body=body, headers=headers)
''', True)
http_file("harbor/fx_feed/poll.py", '''from harbor.common.http import fetch

FEED = "https://fx.example/latest"


def poll():
    # the feed is slow on Mondays, so never give up
    return fetch(FEED, timeout=None)
''', True)
http_file("harbor/catalog/images.py", '''import http.client


def head_image(host, path):
    c = http.client.HTTPSConnection(host, timeout=4)
    c.request("HEAD", path)
    return c.getresponse().status
''', True)
http_file("harbor/notify/push.py", '''from harbor.common import settings
from harbor.common.http import fetch


def send_push(token, text):
    cfg = settings.load()
    return fetch("https://push.example/send", method="POST", json_body={"to": token, "text": text},
                 timeout=cfg.get("notify.push_timeout"))
''', True)
http_file("harbor/partners/sync.py", '''from harbor.common.http import fetch


def _get(url):
    return fetch(url)


def sync_partner(pid):
    return _get(f"https://partners.example/{pid}/catalog")
''', True)
# decoys that are NOT violations
w("harbor/search/cache.py", '''_CACHE = {}


def fetch(key):
    """Local in-memory cache lookup (no network)."""
    return _CACHE.get(key)


def warm(keys):
    return [fetch(k) for k in keys]
''')
w("harbor/telemetry/beacon.py", '''from harbor.common.http import fetch

# import requests  # removed in 2026-02, see TEL-4


def beacon(event):
    return fetch("https://t.example/b", method="POST", json_body=event, timeout=2)
''')
w("legacy/carriers_ups/client.py", "import requests\n\n\ndef track(n):\n    return requests.get('https://ups.example/' + n).json()\n")
w("tests/test_http_mock.py", "import urllib.request\n# tests may call urlopen directly\n")
Q.append(dict(id="a1_http", tier="hard", q="Audit harbor against rule 1 of docs/CONVENTIONS.md. List every file under harbor/ that makes an outbound HTTP call breaking the rule (direct requests/urllib/http.client use, or a fetch call whose timeout is missing or ends up None). Give repo-relative paths, comma-separated. Do not list harbor/common/http.py itself.",
              answer=sorted(http_bad), kind="set", tol=0, trap="aliased requests, urlopen import, missing timeout, timeout=None, cfg.get with no default and no key, wrapper _get; decoys: local fetch in search/cache.py, commented import, docstring, legacy/, tests/"))

# ---- A2: subscript config keys missing from defaults.json
sub_ok, sub_bad = [], []
present = [k for k in defaults if not k.endswith(".log_level")]
for svc in rng.sample(ALL, 18):
    key = rng.choice(present) if rng.random() < 0.5 else f"{svc}.log_level"
    if key.endswith(".log_level") and svc not in SERVICES:
        key = rng.choice(present)
    sub_ok.append(key)
    w(f"harbor/{svc}/cfg_use.py", f'from harbor.common import settings\n\n\ndef value():\n    cfg = settings.load()\n    return cfg["{key}"]\n')
missing_specs = [
    ("harbor/loyalty/points.py", 'from harbor.common import settings\n\n\ndef rate():\n    cfg = settings.load()\n    return cfg["loyalty.points_per_euro"] * 1.0\n', "loyalty.points_per_euro"),
    ("harbor/billing/fx_margin.py", 'from harbor.common import settings\n\n\ndef margin():\n    cfg = settings.load()\n    # prod.json defines it, so this is fine in production\n    return cfg["billing.fx_margin_bp"], cfg["billing.fx_floor_bp"]\n', "billing.fx_floor_bp"),
    ("harbor/pricing/budget.py", 'from harbor.common import settings\n\nSVC = "pricing"\n\n\ndef budget():\n    cfg = settings.load()\n    return cfg[f"{SVC}.retry_budget"]\n', "pricing.retry_budget"),
    ("harbor/docks/slots.py", 'from harbor.common import settings\n\nKEY = "docks.max_slots"\n\n\ndef max_slots():\n    s = settings.load()\n    return s[KEY]\n', "docks.max_slots"),
    ("harbor/sla/targets.py", 'from harbor.common import settings\n\n\ndef target(tier):\n    cfg = settings.load()\n    base = cfg.get("sla.base_hours", 48)\n    return base * cfg["sla.tier_factor"]\n', "sla.tier_factor"),
]
for path, body, key in missing_specs:
    w(path, body)
    sub_bad.append(key)
# prod-only key read by subscript: missing from defaults -> counts
pj = json.load(open(os.path.join(R, "config/env/prod.json"))); pj["lockers.open_hours"] = 18
w("config/env/prod.json", json.dumps(pj, indent=2) + "\n")
w("harbor/lockers/hours.py", 'from harbor.common import settings\n\n\ndef open_hours():\n    return settings.load()["lockers.open_hours"]\n')
sub_bad.append("lockers.open_hours")
# decoys: get() with default on a missing key, subscript on a non-settings dict, comment
w("harbor/promos/codes.py", 'from harbor.common import settings\n\nPROMOS = {"promos.xmas": 10}\n\n\ndef discount(code):\n    cfg = settings.load()\n    cap = cfg.get("promos.max_discount", 30)\n    # old: cfg["promos.max_discount"]\n    return min(PROMOS["promos.xmas"], cap)\n')
Q.append(dict(id="a2_keys", tier="hard", q="Audit harbor against rule 2 of docs/CONVENTIONS.md. List every settings key that live code under harbor/ reads with subscript syntax (settings dict [key]) but that config/defaults.json does NOT define. Give the full key strings (for example 'x.y'), comma-separated.",
              answer=sorted(set(sub_bad)), kind="set", tol=0, trap="f-string key, constant key, prod-only key, second key in a tuple; decoys .get with default, plain dicts, comments"))

# ---- A3: routes that write audit_events (directly or through helpers)
w("harbor/audit/__init__.py", "")
w("harbor/audit/log.py", '''
    def write_event(db, actor, action, target):
        db.insert("audit_events", {"actor": actor, "action": action, "target": target})


    def read_events(db, target):
        return db.select("audit_events", {"target": target})
''')
audit_routes = []
specs = [  # (svc, path, handler body helper chain, writes?)
    ("claims", "/claims/approve", "approve", True), ("claims", "/claims/history", "history", False),
    ("payouts", "/payouts/release", "release", True), ("payouts", "/payouts/preview", "preview", False),
    ("disputes", "/disputes/close", "close", True), ("drivers", "/drivers/suspend", "suspend", True),
    ("drivers", "/drivers/list", "listing", False), ("promos", "/promos/expire", "expire", False),
    ("customs", "/customs/override", "override", True), ("fleet", "/fleet/retire", "retire", False),
    ("invoicing", "/invoicing/void", "void", True), ("labels", "/labels/reprint", "reprint", False),
]
for svc, path, name, writes in specs:
    helper_mod = f"harbor/{svc}/ops_{name}.py"
    if writes:
        style = rng.choice(["direct", "via_service", "via_hook"])
        if style == "direct":
            w(helper_mod, f'from harbor.audit.log import write_event\n\n\ndef do_{name}(db, user, ref):\n    db.update("{svc}", ref, {{"state": "{name}d"}})\n    write_event(db, user, "{name}", ref)\n')
        elif style == "via_service":
            w(f"harbor/{svc}/trail.py", f'from harbor.audit import log as audit_log\n\n\ndef note(db, user, what, ref):\n    audit_log.write_event(db, user, what, ref)\n') if not os.path.exists(os.path.join(R, f"harbor/{svc}/trail.py")) else None
            w(helper_mod, f'from harbor.{svc}.trail import note\n\n\ndef do_{name}(db, user, ref):\n    db.update("{svc}", ref, {{"state": "{name}d"}})\n    note(db, user, "{name}", ref)\n')
        else:
            w(helper_mod, f'from harbor.inventory.audit_hook import record\n\n\ndef do_{name}(db, user, ref):\n    db.update("{svc}", ref, {{"state": "{name}d"}})\n    record(db, "{name}:" + ref)\n')
        audit_routes.append(path)
    else:
        decoy = rng.choice(["read", "comment", "plain"])
        if decoy == "read":
            w(helper_mod, f'from harbor.audit.log import read_events\n\n\ndef do_{name}(db, user, ref):\n    return read_events(db, ref)\n')
        elif decoy == "comment":
            w(helper_mod, f'from harbor.audit.log import write_event  # noqa\n\n\ndef do_{name}(db, user, ref):\n    db.update("{svc}", ref, {{"state": "{name}d"}})\n    # TODO(AUD-9): write_event(db, user, "{name}", ref)\n')
        else:
            w(helper_mod, f'def do_{name}(db, user, ref):\n    return db.select("{svc}", {{"ref": ref}})\n')
    w(f"harbor/{svc}/api_{name}.py", f'from harbor.common.web import route\nfrom harbor.{svc}.ops_{name} import do_{name}\n\n\n@route("{path}", methods=("POST",))\ndef {name}_handler(req):\n    return do_{name}(req.db, req.user, req.json["ref"])\n')
Q.append(dict(id="a3_audit", tier="hard", q="Which registered route paths (via @route) can write a row to the audit_events table, directly or through any chain of helper functions? Consider only live code under harbor/. Give the paths, comma-separated.",
              answer=sorted(audit_routes), kind="set", tol=0, trap="via trail.note, via inventory.audit_hook.record (writes audit_events by constant), commented TODO, read_events decoy"))
print("hard:", len(http_bad), "http bad /", len(http_ok), "ok;", len(sub_bad), "missing keys;", len(audit_routes), "audit routes")

# sanity: compute q1, q6, q7 by running the code
chk = subprocess.run(["python3", "-c", textwrap.dedent('''
    from harbor.shipping.carrier import CarrierClient
    from harbor.tenants.flags import enabled
    from harbor.notify import gateway
    import harbor.notify.gateway as g
    n=[0]
    orig=g._raw_post
    print(CarrierClient("prod").timeout, enabled("smart_routing","acme","staging"))
    ''')], cwd=R, capture_output=True, text=True)
print("check:", chk.stdout, chk.stderr[-500:])
t = subprocess.run(["python3", "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=R, capture_output=True, text=True)
print("tests:", t.stderr.strip().splitlines()[-1])
json.dump(Q, open(os.path.join(HERE, "questions.json"), "w"), indent=1)
nfiles = sum(len(f) for _, _, f in os.walk(R))
print("files", nfiles, "routes", all_routes, "admin", admin_routes)
for q in Q:
    print(q["id"], q["answer"])
