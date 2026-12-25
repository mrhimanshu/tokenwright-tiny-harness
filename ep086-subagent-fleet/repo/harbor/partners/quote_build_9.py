"""partners: helpers for route and order handling."""
from harbor.common import settings

MAX_ROUTES = 355


def check_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, route_state="checked"))
    return out


def format_orders(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def sync_route_order(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.route_weight", 1)
    return round(a * weight + b / 7, 2)
