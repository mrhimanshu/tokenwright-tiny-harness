"""EP067 fake operations world: deterministic tools with a fixed latency, 12 tasks with checkable answers.
Each tool call sleeps LAT seconds (a typical API/database round trip). Unknown ids return an error string."""
import json, re, time

LAT = 1.0

WEATHER = {"Lisbon": (19, "sunny"), "Oslo": (-3, "snow"), "Cairo": (24, "clear"), "Denver": (6, "windy"),
           "Mumbai": (31, "humid"), "Seoul": (2, "cloudy"), "Lima": (22, "overcast"), "Toronto": (-1, "snow"),
           "Perth": (28, "sunny"), "Dublin": (9, "rain")}
STOCK = {"AAPL": 231.40, "MSFT": 512.10, "NVDA": 188.25, "AMZN": 224.80, "GOOG": 201.55, "TSLA": 402.30, "META": 655.00}
FX = {("USD", "EUR"): 0.92, ("USD", "GBP"): 0.79, ("EUR", "USD"): 1.087, ("GBP", "USD"): 1.266, ("USD", "JPY"): 161.8}
CUSTOMERS = {"alice@shop.test": "C-417", "bob@shop.test": "C-238", "carol@shop.test": "C-902", "dave@shop.test": "C-115"}
ORDERS_BY_CUST = {"C-417": ["O-7731", "O-7790"], "C-238": ["O-7702", "O-7744", "O-7812"], "C-902": ["O-7765"], "C-115": ["O-7720", "O-7801"]}
ORDERS = {
    "O-7731": {"date": "2026-12-02", "total_usd": 84.00, "status": "delivered", "tracking": "TRK-5501", "ship_to": "Dublin"},
    "O-7790": {"date": "2026-12-11", "total_usd": 129.50, "status": "shipped", "tracking": "TRK-5577", "ship_to": "Lisbon"},
    "O-7702": {"date": "2026-11-28", "total_usd": 42.00, "status": "delivered", "tracking": "TRK-5480", "ship_to": "Toronto"},
    "O-7744": {"date": "2026-12-05", "total_usd": 310.00, "status": "delivered", "tracking": "TRK-5530", "ship_to": "Toronto"},
    "O-7812": {"date": "2026-12-13", "total_usd": 57.25, "status": "shipped", "tracking": "TRK-5601", "ship_to": "Denver"},
    "O-7765": {"date": "2026-12-08", "total_usd": 199.99, "status": "shipped", "tracking": "TRK-5552", "ship_to": "Perth"},
    "O-7720": {"date": "2026-12-01", "total_usd": 15.00, "status": "delivered", "tracking": "TRK-5495", "ship_to": "Oslo"},
    "O-7801": {"date": "2026-12-12", "total_usd": 76.40, "status": "shipped", "tracking": "TRK-5590", "ship_to": "Seoul"},
}
SHIP = {"TRK-5501": "delivered 4 Dec", "TRK-5577": "in transit, delayed at customs, new ETA 19 Dec", "TRK-5480": "delivered 1 Dec",
        "TRK-5530": "delivered 8 Dec", "TRK-5601": "in transit, on time, ETA 16 Dec", "TRK-5552": "in transit, delayed by weather, new ETA 22 Dec",
        "TRK-5495": "delivered 3 Dec", "TRK-5590": "out for delivery today"}
FILES = {
    "config/api.yaml": "service: api\ntimeout_s: 20\nretries: 3\n",
    "config/worker.yaml": "service: worker\ntimeout_s: 45\nretries: 5\n",
    "config/billing.yaml": "service: billing\ntimeout_s: 30\nretries: 2\n",
    "config/search.yaml": "service: search\ntimeout_s: 60\nretries: 1\n",
    "config/mailer.yaml": "service: mailer\ntimeout_s: 10\nretries: 4\n",
    "docs/START_HERE.md": "The on-call runbook is in docs/runbooks/INDEX.md.\n",
    "docs/runbooks/INDEX.md": "Runbooks: disk-full -> docs/runbooks/disk.md ; queue-stuck -> docs/runbooks/queue.md\n",
    "docs/runbooks/queue.md": "Queue stuck: restart the worker with `svc restart worker --drain`. Escalate to team Falcon after 15 min.\n",
    "docs/runbooks/disk.md": "Disk full: run `cleanup --older-than 7d`. Escalate to team Heron.\n",
}

TOOLS = [
    {"name": "get_weather", "description": "Current weather for a city. Returns temperature in Celsius and conditions.",
     "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}},
    {"name": "get_stock_price", "description": "Latest price in USD for one stock ticker.",
     "input_schema": {"type": "object", "properties": {"ticker": {"type": "string"}}, "required": ["ticker"]}},
    {"name": "get_exchange_rate", "description": "Exchange rate: how many units of `to` one unit of `from` buys.",
     "input_schema": {"type": "object", "properties": {"from": {"type": "string"}, "to": {"type": "string"}}, "required": ["from", "to"]}},
    {"name": "find_customer", "description": "Look up a customer by email. Returns the customer id.",
     "input_schema": {"type": "object", "properties": {"email": {"type": "string"}}, "required": ["email"]}},
    {"name": "list_orders", "description": "List the order ids of a customer id (oldest first).",
     "input_schema": {"type": "object", "properties": {"customer_id": {"type": "string"}}, "required": ["customer_id"]}},
    {"name": "get_order", "description": "Details of one order id: date, total, status, tracking number, ship-to city.",
     "input_schema": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}},
    {"name": "track_shipment", "description": "Carrier status for a tracking number.",
     "input_schema": {"type": "object", "properties": {"tracking": {"type": "string"}}, "required": ["tracking"]}},
    {"name": "read_file", "description": "Read a text file from the ops repository.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
]


def run_tool(name, a):
    """Returns (text, ok). ok False = bad/guessed argument."""
    time.sleep(LAT)
    try:
        if name == "get_weather":
            c = a["city"].strip().title(); t = WEATHER[c]; return json.dumps({"city": c, "temp_c": t[0], "conditions": t[1]}), True
        if name == "get_stock_price":
            k = a["ticker"].strip().upper(); return json.dumps({"ticker": k, "price_usd": STOCK[k]}), True
        if name == "get_exchange_rate":
            k = (a["from"].strip().upper(), a["to"].strip().upper()); return json.dumps({"from": k[0], "to": k[1], "rate": FX[k]}), True
        if name == "find_customer":
            return json.dumps({"customer_id": CUSTOMERS[a["email"].strip().lower()]}), True
        if name == "list_orders":
            return json.dumps({"order_ids": ORDERS_BY_CUST[a["customer_id"].strip()]}), True
        if name == "get_order":
            k = a["order_id"].strip(); return json.dumps({"order_id": k, **ORDERS[k]}), True
        if name == "track_shipment":
            return json.dumps({"tracking": a["tracking"], "status": SHIP[a["tracking"].strip()]}), True
        if name == "read_file":
            return FILES[a["path"].strip().lstrip("./")], True
    except (KeyError, AttributeError):
        return f"error: not found ({json.dumps(a)})", False
    return "error: unknown tool", False


def has(*words):
    return lambda t: all(re.search(w, t, re.I) for w in words)


def num(x, tol=0.6):
    def f(t):
        for m in re.findall(r"-?\d[\d,]*\.?\d*", t):
            try:
                if abs(float(m.replace(",", "")) - x) <= tol:
                    return True
            except ValueError:
                pass
        return False
    return f


# kind: fan = all calls independent; chain = every call needs the previous result; mixed = parallel stages
# ideal = minimum number of tool rounds; calls = minimum number of tool calls
TASKS = {
    "f1_weather": ("fan", "Which of these cities is the warmest right now, and which is the coldest: Lisbon, Oslo, Cairo, Denver, Mumbai, Seoul?",
                   lambda t: has("Mumbai")(t) and has("Oslo")(t), 1, 6),
    "f2_portfolio": ("fan", "I hold 10 AAPL, 4 MSFT, 20 NVDA, 6 AMZN and 3 TSLA. What is my portfolio worth in USD right now?",
                     num(10*231.40 + 4*512.10 + 20*188.25 + 6*224.80 + 3*402.30, 1.0), 1, 5),
    "f3_configs": ("fan", "Read config/api.yaml, config/worker.yaml, config/billing.yaml, config/search.yaml and config/mailer.yaml. Which services have a timeout above 30 seconds?",
                   lambda t: has("worker")(t) and has("search")(t), 1, 5),
    "f4_orders": ("fan", "Check orders O-7731, O-7790, O-7702, O-7744, O-7812, O-7765, O-7720 and O-7801. Which ones are not delivered yet, and what is their combined total in USD?",
                  num(129.50 + 57.25 + 199.99 + 76.40, 0.05), 1, 8),
    "c1_alice": ("chain", "Where is the most recent order of alice@shop.test right now? Give the carrier status.",
                 has("custom"), 4, 4),
    "c2_runbook": ("chain", "Start at docs/START_HERE.md and follow it to the runbook for a stuck queue. What command does it say to run, and which team do we escalate to?",
                   lambda t: has("drain")(t) and has("Falcon")(t), 3, 3),
    "c3_eur": ("chain", "Customer carol@shop.test has one order. What is its total in EUR?",
               num(199.99 * 0.92, 0.05), 3, 4),
    "c4_dave": ("chain", "Find dave@shop.test's latest order and tell me the weather right now in the city it ships to.",
                lambda t: has("Seoul")(t) and (has("cloud")(t) or num(2, 0.01)(t)), 4, 4),
    "m1_four": ("mixed", "For each of these customers, what is the carrier status of their most recent order: alice@shop.test, bob@shop.test, carol@shop.test, dave@shop.test?",
                lambda t: has("custom")(t) and has("on time|ETA 16")(t) and has("weather|22 Dec")(t) and has("out for delivery")(t), 4, 16),
    "m2_cities": ("mixed", "For orders O-7790, O-7812, O-7765 and O-7801, what is the weather right now in each ship-to city?",
                  lambda t: all(has(c)(t) for c in ["Lisbon", "Denver", "Perth", "Seoul"]), 2, 8),
    "m3_gbp": ("mixed", "I hold 5 GOOG, 2 META and 8 NVDA. What is that worth in GBP right now?",
               num((5*201.55 + 2*655.00 + 8*188.25) * 0.79, 1.0), 1, 4),
    "m4_spend": ("mixed", "Who has spent more in total across all their orders, bob@shop.test or alice@shop.test, and by how much in USD?",
                 lambda t: has("bob")(t) and num((42 + 310 + 57.25) - (84 + 129.50), 0.05)(t), 3, 9),
}
