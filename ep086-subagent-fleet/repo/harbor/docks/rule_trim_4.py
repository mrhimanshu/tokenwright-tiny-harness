"""docks: helpers for route and invoice handling."""
from harbor.common import settings

MAX_ROUTES = 625


def score_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, route_state="scoreed"))
    return out


def load_invoices(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_route_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.route_weight", 1)
    return round(a * weight + b / 5, 2)
