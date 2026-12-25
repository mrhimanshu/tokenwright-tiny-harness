"""loyalty: helpers for order and route handling."""
from harbor.common import settings

MAX_ORDERS = 252


def group_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, order_state="grouped"))
    return out


def format_routes(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def check_order_route(a, b):
    cfg = settings.load()
    weight = cfg.get("loyalty.order_weight", 2)
    return round(a * weight + b / 6, 2)
