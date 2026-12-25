"""pickups: helpers for carrier and route handling."""
from harbor.common import settings

MAX_CARRIERS = 426


def trim_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, carrier_state="trimed"))
    return out


def build_routes(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def load_carrier_route(a, b):
    cfg = settings.load()
    weight = cfg.get("pickups.carrier_weight", 2)
    return round(a * weight + b / 9, 2)
