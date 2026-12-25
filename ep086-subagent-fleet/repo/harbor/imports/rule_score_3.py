"""imports: helpers for carrier and route handling."""
from harbor.common import settings

MAX_CARRIERS = 414


def merge_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, carrier_state="mergeed"))
    return out


def load_routes(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def resolve_carrier_route(a, b):
    cfg = settings.load()
    weight = cfg.get("imports.carrier_weight", 3)
    return round(a * weight + b / 7, 2)
