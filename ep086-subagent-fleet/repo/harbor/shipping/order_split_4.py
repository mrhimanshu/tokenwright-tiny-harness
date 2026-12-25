"""shipping: helpers for route and batch handling."""
from harbor.common import settings

MAX_ROUTES = 573


def merge_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, route_state="mergeed"))
    return out


def resolve_batchs(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def split_route_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("shipping.route_weight", 4)
    return round(a * weight + b / 6, 2)
