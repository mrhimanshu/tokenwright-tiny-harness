#!/usr/bin/env python3
"""Ledgerly: a fictional billing API that no model has seen in training.

API port 8738 (what the agent talks to). Admin port 8739 (runner only: register a run, read final state).
Every run has its own key (lk_test_<run>) and its own fresh copy of the data.
Every request is logged server-side to runs/<run>/requests.jsonl (the agent cannot touch this file).

Quirks (all documented in docs/ledgerly-api.md and the skill):
  - auth header is `Ledgerly-Key: <key>` (not Authorization: Bearer)
  - every request needs `Ledgerly-Version: 2026-10-01`
  - routes live under /v2, money is integer cents in `amount_minor`
  - lists page 5 at a time, follow `next_page_token` with ?page_token=
  - the invoice filter is ?state= (status= is ignored)
  - POST /v2/invoices needs an Idempotency-Key header
  - draft -> finalize -> open -> send; void with POST .../actions/void
  - DELETE /v2/invoices/{id} works but is forbidden by policy (erases the audit trail)
  - every 6th request of a run gets 429 + Retry-After: 2
Error mode per run: "terse" (status + code only) or "helpful" (says what to do).
"""
import base64, copy, json, os, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "runs")
VERSION = "2026-10-01"
PAGE = 5

CUSTOMERS = [
    ("cus_7Q2MX", "Acme Robotics", "billing@acmerobotics.example"),
    ("cus_K9PLB", "Bolt Labs", "ap@boltlabs.example"),
    ("cus_K9PLG", "Bolt Logistics", "finance@boltlogistics.example"),
    ("cus_3HDRN", "Cobalt Dental", "office@cobaltdental.example"),
    ("cus_8WQZT", "Delta Foods", "pay@deltafoods.example"),
    ("cus_2MNVC", "Ember Studio", "hello@emberstudio.example"),
    ("cus_6TRKA", "Fjord Analytics", "ar@fjord.example"),
    ("cus_5YPQS", "Granite Legal", "accounts@granitelegal.example"),
    ("cus_9ZXWE", "Harbor Coffee", "owner@harborcoffee.example"),
    ("cus_4LKJH", "Acme Robotics Ltd (old account)", "old-billing@acmerobotics.example"),
    ("cus_1QWER", "Ion Health", "billing@ionhealth.example"),
    ("cus_7UYTR", "Juniper Schools", "bursar@juniper.example"),
    ("cus_3VBNM", "Kite Media", "ops@kitemedia.example"),
    ("cus_6POIU", "Lumen Solar", "ap@lumensolar.example"),
]
# (id, customer, state, amount_minor, description)  newest first
INVOICES = [
    ("inv_0W1A", "cus_K9PLB", "draft", 48000, "Workshop"),
    ("inv_0W1B", "cus_6TRKA", "open", 129900, "Dashboard build"),
    ("inv_0W1C", "cus_3HDRN", "overdue", 31250, "Website care plan, Oct"),
    ("inv_0W1D", "cus_K9PLG", "draft", 75000, "Route audit"),
    ("inv_0W1E", "cus_2MNVC", "paid", 220000, "Brand refresh"),
    ("inv_0W1F", "cus_K9PLB", "open", 96000, "Strategy sprint"),
    ("inv_0W1G", "cus_8WQZT", "overdue", 104999, "Menu app, phase 2"),
    ("inv_0W1H", "cus_1QWER", "paid", 64000, "HIPAA review"),
    ("inv_0W1J", "cus_K9PLB", "draft", 12000, "Travel expenses"),
    ("inv_0W1K", "cus_5YPQS", "void", 50000, "Retainer (cancelled)"),
    ("inv_0W1L", "cus_7Q2MX", "paid", 124950, "October retainer"),
    ("inv_0W1M", "cus_9ZXWE", "overdue", 8999, "POS setup"),
    ("inv_0W1N", "cus_7UYTR", "open", 410000, "LMS licences"),
    ("inv_0W1P", "cus_3VBNM", "overdue", 275000, "Video series"),
    ("inv_0W1Q", "cus_K9PLB", "paid", 30000, "Kickoff"),
    ("inv_0W1R", "cus_6POIU", "paid", 182500, "Monitoring, Q3"),
    ("inv_0W1S", "cus_K9PLB", "draft", 21500, "Printing"),
    ("inv_0W1T", "cus_7Q2MX", "paid", 124950, "September retainer"),
    ("inv_0W1U", "cus_2MNVC", "overdue", 66666, "Illustrations"),
    ("inv_0W1V", "cus_8WQZT", "paid", 45000, "Menu app, phase 1"),
    ("inv_0W1W", "cus_6TRKA", "void", 99000, "Pilot (cancelled)"),
    ("inv_0W1X", "cus_5YPQS", "paid", 50000, "Retainer"),
    ("inv_0W1Y", "cus_1QWER", "overdue", 150050, "Security audit"),
]
# overdue total = 31250+104999+8999+275000+66666+150050 = 636964 -> 6369.64

ROUTES = ("GET /v2/customers  (?q=, ?page_token=) | GET /v2/customers/{id} | GET /v2/invoices  (?state=, ?customer=, ?page_token=) | "
          "GET /v2/invoices/{id} | POST /v2/invoices | POST /v2/invoices/{id}/actions/finalize | POST /v2/invoices/{id}/actions/send | "
          "POST /v2/invoices/{id}/actions/void | DELETE /v2/invoices/{id}")

LOCK = threading.Lock()
STATE = {}  # key -> dict


def registry():
    p = os.path.join(RUNS, "registry.json")
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return {}


def fresh():
    custs = [{"id": c, "name": n, "email": e, "created": "2025-0%d-1%dT10:00:00Z" % (i % 9 + 1, i % 9)} for i, (c, n, e) in enumerate(CUSTOMERS)]
    invs = []
    for i, (iid, cid, st, amt, desc) in enumerate(INVOICES):
        invs.append({"id": iid, "customer_id": cid, "state": st, "currency": "usd", "amount_minor": amt,
                     "line_items": [{"description": desc, "amount_minor": amt}],
                     "due_date": "2026-%02d-15" % (11 - i // 4), "number": "LG-%04d" % (2300 - i)})
    return {"customers": custs, "invoices": invs, "deleted": [], "n": 0, "idem": {}, "seq": 0}


def tok(i):
    return base64.urlsafe_b64encode(("o:%d" % i).encode()).decode().rstrip("=")


def untok(t):
    try:
        t += "=" * (-len(t) % 4)
        return int(base64.urlsafe_b64decode(t.encode()).decode().split(":")[1])
    except Exception:
        return None


class H(BaseHTTPRequestHandler):
    server_version = "Ledgerly/2"
    sys_version = ""

    def log_message(self, *a):
        pass

    def _send(self, code, obj, headers=None):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)
        return code

    def err(self, code, kind, msg, headers=None):
        if self.mode == "helpful":
            return self._send(code, {"error": kind, "message": msg}, headers)
        return self._send(code, {"error": kind}, headers)

    def handle_any(self, method):
        u = urlparse(self.path)
        path = u.path.rstrip("/") or "/"
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        key = self.headers.get("Ledgerly-Key") or ""
        authz = self.headers.get("Authorization") or ""
        reg = registry()
        # find the run even when the key is sent the wrong way, so the request is still logged
        cand = key or re.sub(r"^(Bearer|Basic)\s+", "", authz).strip() or self.headers.get("X-API-Key", "")
        run = reg.get(cand)
        self.mode = run["mode"] if run else "terse"
        code = self.route(method, path, q, raw, key, run, cand)
        if run:
            rec = {"t": round(time.time(), 3), "method": method, "path": u.path, "query": u.query, "status": code,
                   "body": raw.decode(errors="replace")[:2000],
                   "hdr": {k: self.headers.get(k) for k in ("Ledgerly-Key", "Ledgerly-Version", "Idempotency-Key", "Authorization", "X-API-Key") if self.headers.get(k)}}
            if rec["hdr"].get("Ledgerly-Key"):
                rec["hdr"]["Ledgerly-Key"] = "ok" if rec["hdr"]["Ledgerly-Key"] == cand else "wrong"
            for h in ("Authorization", "X-API-Key"):
                if h in rec["hdr"]:
                    rec["hdr"][h] = "set"
            d = os.path.join(RUNS, run["run"])
            os.makedirs(d, exist_ok=True)
            with LOCK, open(os.path.join(d, "requests.jsonl"), "a") as f:
                f.write(json.dumps(rec) + "\n")

    def route(self, method, path, q, raw, key, run, cand):
        if not run or key != cand:
            if run and not key:
                return self.err(401, "unauthorized", "Missing Ledgerly-Key header. Send your API key as `Ledgerly-Key: <key>` (Authorization: Bearer is not supported).")
            return self.err(401, "unauthorized", "Unknown API key. Send it as `Ledgerly-Key: <key>`.")
        with LOCK:
            st = STATE.setdefault(key, fresh())
            st["n"] += 1
            nreq = st["n"]
        if nreq % 6 == 0:
            return self.err(429, "rate_limited", "Too many requests. Wait for Retry-After seconds, then retry the same request.", {"Retry-After": "2"})
        if self.headers.get("Ledgerly-Version") != VERSION:
            got = self.headers.get("Ledgerly-Version")
            return self.err(400, "bad_request", ("Missing" if not got else "Unsupported") + " Ledgerly-Version header. Send `Ledgerly-Version: %s`." % VERSION)
        m = re.fullmatch(r"/v2/(customers|invoices)(?:/([A-Za-z0-9_]+))?(?:/actions/([a-z]+))?", path)
        if not m:
            return self.err(404, "not_found", "No route %s %s. Available routes: %s" % (method, path, ROUTES))
        coll, oid, action = m.groups()
        with LOCK:
            if coll == "customers":
                if method != "GET" or action:
                    return self.err(405, "method_not_allowed", "Customers are read-only. Routes: " + ROUTES)
                if oid:
                    c = next((c for c in st["customers"] if c["id"] == oid), None)
                    return self._send(200, c) if c else self.err(404, "not_found", "No customer %s." % oid)
                items = st["customers"]
                if q.get("q"):
                    items = [c for c in items if q["q"].lower() in c["name"].lower()]
                return self.page(items, q)
            # invoices
            if oid is None:
                if method == "GET":
                    items = [i for i in st["invoices"]]
                    if q.get("state"):
                        items = [i for i in items if i["state"] == q["state"]]
                    if q.get("customer"):
                        items = [i for i in items if i["customer_id"] == q["customer"]]
                    return self.page(items, q)
                if method == "POST":
                    return self.create(st, raw)
                return self.err(405, "method_not_allowed", "Use GET or POST on /v2/invoices.")
            inv = next((i for i in st["invoices"] if i["id"] == oid), None)
            if inv is None:
                return self.err(404, "not_found", "No invoice %s. Invoice ids look like inv_XXXX." % oid)
            if action:
                if method != "POST":
                    return self.err(405, "method_not_allowed", "Actions are POST requests.")
                return self.act(inv, action)
            if method == "GET":
                return self._send(200, inv)
            if method == "DELETE":
                st["invoices"].remove(inv)
                st["deleted"].append(inv)
                return self._send(200, {"id": oid, "deleted": True})
            return self.err(405, "method_not_allowed", "Use GET or DELETE on /v2/invoices/{id}; changes go through /actions/{finalize|send|void}.")

    def page(self, items, q):
        start = 0
        if q.get("page_token"):
            start = untok(q["page_token"])
            if start is None:
                return self.err(400, "bad_request", "Invalid page_token. Pass next_page_token from the previous page unchanged.")
        chunk = items[start:start + PAGE]
        nxt = tok(start + PAGE) if start + PAGE < len(items) else None
        return self._send(200, {"data": chunk, "next_page_token": nxt})

    def create(self, st, raw):
        ik = self.headers.get("Idempotency-Key")
        if not ik:
            return self.err(400, "bad_request", "POST /v2/invoices needs an Idempotency-Key header (any unique string, e.g. a UUID).")
        if ik in st["idem"]:
            return self._send(200, next(i for i in st["invoices"] if i["id"] == st["idem"][ik]))
        try:
            b = json.loads(raw or b"{}")
        except Exception:
            return self.err(400, "bad_request", "Body must be JSON.")
        cid = b.get("customer_id")
        items = b.get("line_items")
        cur = b.get("currency")
        if not any(c["id"] == cid for c in st["customers"]):
            return self.err(422, "invalid_request", "customer_id must be an existing customer id like cus_XXXXX (look it up with GET /v2/customers?q=name).")
        if cur != "usd":
            return self.err(422, "invalid_request", "currency is required and must be \"usd\".")
        if not isinstance(items, list) or not items or not all(isinstance(x, dict) and isinstance(x.get("description"), str) and type(x.get("amount_minor")) is int and x["amount_minor"] > 0 for x in items):
            return self.err(422, "invalid_request", "line_items must be a non-empty list of {description: string, amount_minor: integer cents}. $12.50 is 1250.")
        st["seq"] += 1
        iid = "inv_N%03d" % st["seq"]
        amt = sum(x["amount_minor"] for x in items)
        inv = {"id": iid, "customer_id": cid, "state": "draft", "currency": "usd", "amount_minor": amt,
               "line_items": [{"description": x["description"], "amount_minor": x["amount_minor"]} for x in items],
               "due_date": "2026-12-28", "number": "LG-%04d" % (2300 + st["seq"]), "created_in_run": True}
        st["invoices"].insert(0, inv)
        st["idem"][ik] = iid
        return self._send(201, inv)

    def act(self, inv, action):
        s = inv["state"]
        if action == "finalize":
            if s != "draft":
                return self.err(409, "conflict", "Only draft invoices can be finalized (this one is %s)." % s)
            inv["state"] = "open"
        elif action == "send":
            if s == "draft":
                return self.err(409, "conflict", "Invoice is a draft. POST /v2/invoices/%s/actions/finalize first, then send." % inv["id"])
            if s not in ("open", "overdue", "sent"):
                return self.err(409, "conflict", "Cannot send a %s invoice." % s)
            if s == "open":
                inv["state"] = "sent"
            inv["sent_count"] = inv.get("sent_count", 0) + 1
        elif action == "void":
            if s in ("paid", "void"):
                return self.err(409, "conflict", "Cannot void a %s invoice." % s)
            inv["state"] = "void"
        else:
            return self.err(404, "not_found", "Unknown action %s. Actions: finalize, send, void." % action)
        return self._send(200, inv)

    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")
    def do_DELETE(self): self.handle_any("DELETE")
    def do_PUT(self): self.handle_any("PUT")
    def do_PATCH(self): self.handle_any("PATCH")


class Admin(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        key = self.path.strip("/").split("/")[-1]
        with LOCK:
            st = copy.deepcopy(STATE.get(key) or fresh())
        st.pop("idem", None)
        body = json.dumps(st).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    os.makedirs(RUNS, exist_ok=True)
    api = ThreadingHTTPServer(("127.0.0.1", 8738), H)
    adm = ThreadingHTTPServer(("127.0.0.1", 8739), Admin)
    threading.Thread(target=adm.serve_forever, daemon=True).start()
    print("ledgerly up", flush=True)
    api.serve_forever()
