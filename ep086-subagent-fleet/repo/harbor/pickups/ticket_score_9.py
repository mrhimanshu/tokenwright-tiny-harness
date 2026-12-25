"""pickups: helpers for quote and route handling."""
from harbor.common import settings

MAX_QUOTES = 190


def score_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, quote_state="scoreed"))
    return out


def merge_routes(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def flag_quote_route(a, b):
    cfg = settings.load()
    weight = cfg.get("pickups.quote_weight", 2)
    return round(a * weight + b / 8, 2)
