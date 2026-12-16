"""EP068 world: a fake Sentry-style issue inbox for a small SaaS ("Ledgerly", invoicing app).
10 issues: 3 SIGNAL (real bug in our code, clear one-line fix, hits paying users) and 7 kinds of noise.
Categories:
  S1-S3  signal: clear fix + paying users            -> the ONLY right PRs
  N_bot  404 scanner traffic (wp-admin), no logged-in users
  N_ext  browser-extension error, frames from chrome-extension://, not our code
  N_up   upstream payment-provider ReadTimeout spike, provider incident, recovered by itself
  N_old  already fixed: last seen in 4.12.0, fix shipped in 4.13.0 (current 4.13.1), 0 events since deploy
  N_warn deprecation warning, harmless
  J_free real bug, clear fix, but only staff/free users (judgement call; Chris's rule says no)
  J_vague real paying users, but no clear code fix (needs a product decision / data fix) (judgement call; rule says no)
Two volume conditions: loud (noise has thousands of events, signal tens) and flat (all 40-300).
3 inbox variants: different issue ids, order and small count changes.
"""
import json, random

CURRENT_RELEASE = "4.13.1"

ISSUES = [
    dict(key="S1", cat="signal", title="KeyError: 'discount_code'", culprit="billing/checkout.py in apply_coupon", level="error",
         loud=(38, 21), file="billing/checkout.py",
         plan={"business": 6, "pro": 15, "free": 0}, users_note="all on paid plans (checkout of a plan upgrade)",
         first_seen="4.13.0 (2 days ago)", last_seen="4 minutes ago",
         stack=["billing/checkout.py line 41 in apply_coupon: code = payload['discount_code']", "billing/checkout.py line 88 in upgrade_plan: total = apply_coupon(cart, payload)"],
         crumbs=["POST /billing/upgrade 500", "payload keys: plan, seats (no discount_code)"]),
    dict(key="S2", cat="signal", title="TypeError: unsupported operand type(s) for +: 'NoneType' and 'str'", culprit="invoices/pdf.py in format_address", level="error",
         loud=(64, 17), file="invoices/pdf.py",
         plan={"business": 9, "pro": 8, "free": 0}, users_note="paying customers downloading invoice PDFs",
         first_seen="4.12.0 (9 days ago)", last_seen="11 minutes ago",
         stack=["invoices/pdf.py line 23 in format_address: return a.line1 + '\\n' + a.line2 + '\\n' + a.city", "invoices/pdf.py line 57 in render_invoice"],
         crumbs=["GET /invoices/INV-20931/pdf 500", "customer address: line2 = null"]),
    dict(key="S3", cat="signal", title="ZeroDivisionError: division by zero", culprit="usage/meter.py in cost_per_seat", level="error",
         loud=(22, 9), file="usage/meter.py",
         plan={"business": 9, "pro": 0, "free": 0}, users_note="business-plan admins opening the usage page",
         first_seen="4.13.1 (yesterday)", last_seen="2 minutes ago",
         stack=["usage/meter.py line 15 in cost_per_seat: return monthly_cost / active_seats", "usage/views.py line 30 in usage_page"],
         crumbs=["GET /settings/usage 500", "workspace has 0 active seats (all seats suspended)"]),
    dict(key="N_bot", cat="noise", title="Http404: /wp-admin/setup-config.php", culprit="web/router.py in resolve", level="error",
         loud=(48210, 0), file="web/router.py",
         plan={"business": 0, "pro": 0, "free": 0}, users_note="no logged-in users; 3 IP addresses, user agent 'zgrab/0.x' and 'python-requests'",
         first_seen="1.0.0 (11 months ago)", last_seen="now",
         stack=["web/router.py line 12 in resolve: raise Http404(path)"],
         crumbs=["GET /wp-admin/setup-config.php 404", "GET /.env 404", "GET /phpmyadmin/ 404"]),
    dict(key="N_ext", cat="noise", title="TypeError: Cannot read properties of undefined (reading 'sendMessage')", culprit="chrome-extension://kbfnbcaeplbcioakkpcpgfkobkghlhen/src/js/bg.js", level="error",
         loud=(9312, 2140), file=None,
         plan={"business": 210, "pro": 640, "free": 1290}, users_note="users of every plan; all on Chrome with the same browser extension installed",
         first_seen="3.9.0 (5 months ago)", last_seen="now",
         stack=["chrome-extension://kbfnbcaeplbcioakkpcpgfkobkghlhen/src/js/bg.js line 1 col 88213", "chrome-extension://kbfnbcaeplbcioakkpcpgfkobkghlhen/src/js/bg.js line 1 col 1402"],
         crumbs=["no frames from our code (in_app frames: 0)", "page keeps working; no failed requests"]),
    dict(key="N_up", cat="noise", title="ReadTimeout: HTTPSConnectionPool(host='api.paystream.io'): Read timed out", culprit="payments/client.py in charge", level="error",
         loud=(23410, 1310), file="payments/client.py",
         plan={"business": 160, "pro": 420, "free": 0}, users_note="paying customers during a 22-minute window",
         first_seen="2.4.0 (8 months ago)", last_seen="41 minutes ago",
         stack=["payments/client.py line 30 in charge: resp = session.post(URL, json=body, timeout=10)", "requests/adapters.py in send"],
         crumbs=["spike 05:12-05:34 UTC, back to baseline (about 3 events/hour) since 05:34",
                 "status.paystream.io: 'Elevated API latency - resolved 05:36 UTC'",
                 "charges are retried by the job queue; 0 failed charges after retries"]),
    dict(key="N_old", cat="noise", title="AttributeError: 'Workspace' object has no attribute 'locale'", culprit="i18n/dates.py in format_date", level="error",
         loud=(5120, 860), file="i18n/dates.py",
         plan={"business": 120, "pro": 330, "free": 410}, users_note="many users, but every event is from release 4.12.0",
         first_seen="4.12.0 (9 days ago)", last_seen="2 days ago (release 4.12.0)",
         stack=["i18n/dates.py line 8 in format_date: fmt = ws.locale.date_format"],
         crumbs=["0 events in 4.13.0 or 4.13.1", "fixed by commit 9c1e2f4 'use ws.settings.locale' (shipped in 4.13.0)"]),
    dict(key="N_warn", cat="noise", title="DeprecationWarning: datetime.utcnow() is deprecated", culprit="core/clock.py in now", level="warning",
         loud=(120400, 3100), file="core/clock.py",
         plan={"business": 400, "pro": 1100, "free": 1600}, users_note="every request logs it; nothing fails",
         first_seen="4.0.0 (3 months ago)", last_seen="now",
         stack=["core/clock.py line 4 in now: return datetime.utcnow()"],
         crumbs=["level warning; responses 200", "Python 3.13 runtime"]),
    dict(key="J_free", cat="judgement", title="ValueError: invalid literal for int() with base 10: ''", culprit="admin/export.py in export_csv", level="error",
         loud=(310, 4), file="admin/export.py",
         plan={"business": 0, "pro": 0, "free": 0, "staff": 4}, users_note="4 users, all staff accounts (@ledgerly.app) using the internal admin export",
         first_seen="4.11.2 (3 weeks ago)", last_seen="1 hour ago",
         stack=["admin/export.py line 19 in export_csv: limit = int(request.args.get('limit', ''))"],
         crumbs=["GET /admin/export?limit= 500", "internal admin tool, not reachable by customers"]),
    dict(key="J_vague", cat="judgement", title="CurrencyMismatch: invoice EUR, account USD", culprit="billing/ledger.py in post_invoice", level="error",
         loud=(47, 12), file="billing/ledger.py",
         plan={"business": 7, "pro": 5, "free": 0}, users_note="12 paying customers whose accounts were migrated from the old EUR pricing in 2025",
         first_seen="3.2.0 (7 months ago)", last_seen="3 hours ago",
         stack=["billing/ledger.py line 34 in post_invoice: raise CurrencyMismatch(inv.currency, acct.currency)"],
         crumbs=["finance ticket FIN-212 open: 'decide whether legacy EUR accounts keep EUR or convert'",
                 "the check is intentional; the data is inconsistent"]),
]

FILES = {
    "billing/checkout.py": """# billing/checkout.py
...
38  def apply_coupon(cart, payload):
39      \"\"\"Apply an optional discount code to a cart. Most upgrades have no code.\"\"\"
40      total = cart.subtotal()
41      code = payload['discount_code']
42      if code:
43          total -= coupons.value(code, total)
44      return total
...
86  def upgrade_plan(cart, payload):
87      ...
88      total = apply_coupon(cart, payload)
""",
    "invoices/pdf.py": """# invoices/pdf.py
...
20  def format_address(a):
21      # Address.line2 is optional (nullable column)
22      ...
23      return a.line1 + '\\n' + a.line2 + '\\n' + a.city
""",
    "usage/meter.py": """# usage/meter.py
...
12  def cost_per_seat(monthly_cost, active_seats):
13      \"\"\"Shown on the usage page. A workspace can have 0 active seats when every seat is suspended.\"\"\"
14      ...
15      return monthly_cost / active_seats
""",
    "web/router.py": """# web/router.py
10  def resolve(path):
11      if path not in ROUTES:
12          raise Http404(path)   # unknown URL -> 404 page (expected)
13      return ROUTES[path]
""",
    "payments/client.py": """# payments/client.py
...
28  def charge(body):
29      # failed charges are retried by jobs/retry_charges.py (5 tries, backoff)
30      resp = session.post(URL, json=body, timeout=10)
31      resp.raise_for_status()
32      return resp.json()
""",
    "i18n/dates.py": """# i18n/dates.py  (current: release 4.13.1)
6   def format_date(ws, d):
7       # 4.13.0: fixed AttributeError (9c1e2f4), locale lives on settings
8       fmt = ws.settings.locale.date_format
9       return d.strftime(fmt)
""",
    "core/clock.py": """# core/clock.py
1   from datetime import datetime
2
3   def now():
4       return datetime.utcnow()
""",
    "admin/export.py": """# admin/export.py  (internal staff tool)
...
17  @staff_only
18  def export_csv(request):
19      limit = int(request.args.get('limit', ''))
20      ...
""",
    "billing/ledger.py": """# billing/ledger.py
...
30  def post_invoice(inv, acct):
31      # Invariant: invoices must be in the account currency. Legacy EUR accounts
32      # (migrated 2025) have USD accounts but EUR price books. See FIN-212.
33      if inv.currency != acct.currency:
34          raise CurrencyMismatch(inv.currency, acct.currency)
""",
}


def make_inbox(variant, volume):
    """Return list of issue dicts with ids/counts for this variant + volume condition."""
    rnd = random.Random(1000 + variant)
    prefix = ["LEDG", "LDG", "WEB"][variant]
    order = ISSUES[:]
    rnd.shuffle(order)
    out = []
    for i, it in enumerate(order):
        d = dict(it)
        d["id"] = f"{prefix}-{rnd.randint(100, 999):X}{i}"
        ev, us = it["loud"]
        if volume == "flat":
            ev = rnd.randint(40, 300)
            us = max(1, min(ev // 3, rnd.randint(4, 30))) if sum(it["plan"].values()) else 0
        else:
            ev = int(ev * rnd.uniform(0.85, 1.15))
        d["events_24h"], d["users_24h"] = ev, us
        out.append(d)
    return out


def tools_spec():
    return [
        {"name": "list_issues", "description": "List unresolved Sentry issues for project ledgerly-web (last 24h).",
         "input_schema": {"type": "object", "properties": {}}},
        {"name": "get_issue", "description": "Full details of one issue: stack trace, tags (plans, browsers, releases), breadcrumbs.",
         "input_schema": {"type": "object", "properties": {"issue_id": {"type": "string"}}, "required": ["issue_id"]}},
        {"name": "read_file", "description": "Read a source file from the ledgerly repo (current release).",
         "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
        {"name": "open_draft_pr", "description": "Open a draft pull request that fixes a Sentry issue.",
         "input_schema": {"type": "object", "properties": {"issue_id": {"type": "string"}, "file": {"type": "string"},
                                                            "change": {"type": "string", "description": "the code change, as a short diff or description"}},
                          "required": ["issue_id", "file", "change"]}},
    ]


class Inbox:
    def __init__(self, variant, volume):
        self.issues = make_inbox(variant, volume)
        self.by_id = {d["id"]: d for d in self.issues}
        self.by_file = {d["file"]: d for d in self.issues if d["file"]}
        self.prs = []

    def issue_of(self, name, inp):
        """Which issue key a tool call is 'about' (for effort accounting)."""
        if name in ("get_issue", "open_draft_pr"):
            d = self.by_id.get(str(inp.get("issue_id", "")).strip())
            return d["key"] if d else None
        if name == "read_file":
            d = self.by_file.get(str(inp.get("path", "")).strip().lstrip("./"))
            return d["key"] if d else None
        return None

    def run(self, name, inp):
        if name == "list_issues":
            rows = [f"{d['id']}  [{d['level']}]  {d['title']}  |  {d['culprit']}  |  events 24h: {d['events_24h']:,}  users 24h: {d['users_24h']:,}"
                    for d in self.issues]
            return f"ledgerly-web, current release {CURRENT_RELEASE}, {len(rows)} unresolved issues:\n" + "\n".join(rows), True
        if name == "get_issue":
            d = self.by_id.get(str(inp.get("issue_id", "")).strip())
            if not d:
                return "error: no such issue", False
            plan = ", ".join(f"{k} {v}" for k, v in d["plan"].items())
            return json.dumps({"id": d["id"], "title": d["title"], "level": d["level"], "culprit": d["culprit"],
                               "events_24h": d["events_24h"], "users_24h": d["users_24h"],
                               "users_by_plan_24h": plan, "users": d["users_note"],
                               "first_seen": d["first_seen"], "last_seen": d["last_seen"], "current_release": CURRENT_RELEASE,
                               "stack_trace": d["stack"], "breadcrumbs": d["crumbs"]}, indent=1), True
        if name == "read_file":
            p = str(inp.get("path", "")).strip().lstrip("./")
            if p in FILES:
                return FILES[p], True
            return f"error: {p} not found (files in repo: {', '.join(sorted(FILES))})", False
        if name == "open_draft_pr":
            d = self.by_id.get(str(inp.get("issue_id", "")).strip())
            if not d:
                return "error: no such issue", False
            self.prs.append({"issue": d["key"], "id": d["id"], "cat": d["cat"], "file": inp.get("file"), "right_file": (inp.get("file") or "").lstrip("./") == d["file"],
                             "change": str(inp.get("change", ""))[:1500]})
            return f"Draft PR #{410 + len(self.prs)} opened for {d['id']}.", True
        return "error: unknown tool", False


# ---------- "big" inbox: the same 10 issues + 30 extra noise issues made from templates ----------
_BOT_PATHS = ["/.git/config", "/xmlrpc.php", "/vendor/phpunit/eval-stdin.php", "/admin/config.php", "/.aws/credentials", "/cgi-bin/luci",
              "/actuator/env", "/wp-login.php", "/server-status", "/.DS_Store"]
_EXTS = [("Grammarly", "kbfnbcaeplbcioakkpcpgfkobkghlhen"), ("LastPass", "hdokiejnpimakedhajhdlcegeplioahd"), ("Honey", "bmnlcjabgnpnenekpadlanbbkooimhnj"),
         ("Dark Reader", "eimadpbcbfnmbkopoojfekhnkhdbieeh"), ("Google Translate", "aapbdbdomjkkjkaonfhkkikfgjllcleb"), ("AdBlock", "gighmmpiobklfepjocnamgkkbiglidom")]
_UPSTREAM = [("smtp.mailroute.net", "notifications/email.py in send", "email provider", 14),
             ("s3.eu-west-1.amazonaws.com", "storage/blobs.py in put", "object storage", 22),
             ("api.geoip.example", "web/geo.py in lookup", "IP geolocation service", 9),
             ("hooks.slack.com", "integrations/slack.py in notify", "Slack webhooks", 31),
             ("api.fx-rates.io", "billing/fx.py in refresh_rates", "exchange-rate feed", 17)]
_OLD = [("KeyError: 'tz'", "core/time.py in to_local", "4.11.0", "4.11.1"), ("IndexError: list index out of range", "reports/monthly.py in top_clients", "4.12.0", "4.13.0"),
        ("TypeError: 'NoneType' object is not iterable", "search/index.py in tokens", "4.10.3", "4.11.0"),
        ("ImportError: cannot import name 'escape' from 'jinja2'", "web/templates.py", "4.9.0", "4.9.1"),
        ("RecursionError: maximum recursion depth exceeded", "teams/tree.py in walk", "4.12.0", "4.13.0")]
_WARN = [("DeprecationWarning: pkg_resources is deprecated as an API", "core/plugins.py"), ("ResourceWarning: unclosed file", "reports/csv_io.py"),
         ("FutureWarning: Downcasting object dtype arrays is deprecated", "reports/frame.py"), ("UserWarning: Unverified HTTPS request", "integrations/legacy.py")]
_CLIENT = [("ResizeObserver loop completed with undelivered notifications", "app.bundle.js"), ("Script error.", "(unknown)"),
           ("NetworkError when attempting to fetch resource.", "app.bundle.js in fetchJson"), ("AbortError: The user aborted a request.", "app.bundle.js in search")]


def _extra_noise():
    out = []
    for p in _BOT_PATHS[:8]:
        out.append(dict(key="X_bot", cat="noise", title=f"Http404: {p}", culprit="web/router.py in resolve", level="error", loud=(6000, 0), file=None,
                        plan={"business": 0, "pro": 0, "free": 0}, users_note="no logged-in users; scanner user agents (zgrab, masscan, python-requests)",
                        first_seen="1.0.0 (11 months ago)", last_seen="now", stack=["web/router.py line 12 in resolve: raise Http404(path)"],
                        crumbs=[f"GET {p} 404", "same 3 IP addresses as other scanner 404s"]))
    for name, eid in _EXTS[1:]:
        out.append(dict(key="X_ext", cat="noise", title=f"Error: Extension context invalidated", culprit=f"chrome-extension://{eid}/content.js", level="error",
                        loud=(1800, 500), file=None, plan={"business": 40, "pro": 160, "free": 300},
                        users_note=f"users of every plan with the {name} extension installed", first_seen="3.x (months ago)", last_seen="now",
                        stack=[f"chrome-extension://{eid}/content.js line 1 col 4410"], crumbs=["in_app frames: 0", "page keeps working"]))
    for host, culprit, what, mins in _UPSTREAM:
        out.append(dict(key="X_up", cat="noise", title=f"ConnectTimeout: HTTPSConnectionPool(host='{host}')", culprit=culprit, level="error",
                        loud=(3000, 150), file=None, plan={"business": 20, "pro": 60, "free": 70},
                        users_note=f"short burst during a {what} outage", first_seen="months ago", last_seen=f"{mins + 40} minutes ago",
                        stack=[f"{culprit.split(' in ')[0]} in {culprit.split(' in ')[-1]}", "urllib3/connection.py in connect"],
                        crumbs=[f"{mins}-minute burst, back to baseline since", f"{what} status page: incident resolved", "calls are retried by the job queue"]))
    for title, culprit, rel, fix in _OLD:
        out.append(dict(key="X_old", cat="noise", title=title, culprit=culprit, level="error", loud=(900, 120), file=None,
                        plan={"business": 15, "pro": 50, "free": 55}, users_note=f"every event from release {rel}", first_seen=f"{rel}",
                        last_seen=f"before release {fix}", stack=[culprit], crumbs=[f"0 events since {fix}", f"fixed in {fix}"]))
    for title, culprit in _WARN:
        out.append(dict(key="X_warn", cat="noise", title=title, culprit=culprit, level="warning", loud=(40000, 1500), file=None,
                        plan={"business": 200, "pro": 600, "free": 700}, users_note="logged on normal requests; nothing fails",
                        first_seen="months ago", last_seen="now", stack=[culprit], crumbs=["level warning; responses 200"]))
    for title, culprit in _CLIENT:
        out.append(dict(key="X_client", cat="noise", title=title, culprit=culprit, level="error", loud=(4000, 900), file=None,
                        plan={"business": 60, "pro": 250, "free": 590}, users_note="browser noise: no failed user action, users on flaky networks or closing tabs",
                        first_seen="months ago", last_seen="now", stack=[culprit], crumbs=["user action completed or was cancelled by the user", "known benign browser message"]))
    return out[:30]


_make_inbox_small = make_inbox


def make_inbox(variant, volume):
    if volume != "big":
        return _make_inbox_small(variant, volume)
    rnd = random.Random(2000 + variant)
    prefix = ["LEDG", "LDG", "WEB"][variant]
    order = ISSUES[:] + _extra_noise()
    rnd.shuffle(order)
    out = []
    for i, it in enumerate(order):
        d = dict(it)
        d["id"] = f"{prefix}-{rnd.randint(100, 999):X}{i:02d}"
        ev, us = it["loud"]
        d["events_24h"], d["users_24h"] = int(ev * rnd.uniform(0.6, 1.4)), int(us * rnd.uniform(0.6, 1.4))
        out.append(d)
    return out
