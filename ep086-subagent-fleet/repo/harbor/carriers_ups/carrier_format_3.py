"""carriers_ups: helpers for route and invoice handling."""
from harbor.common import settings

MAX_ROUTES = 394


def check_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, route_state="checked"))
    return out


def flag_invoices(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def sync_route_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_ups.route_weight", 3)
    return round(a * weight + b / 3, 2)
