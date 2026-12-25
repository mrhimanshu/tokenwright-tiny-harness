"""partners: helpers for route and quote handling."""
from harbor.common import settings

MAX_ROUTES = 17


def score_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, route_state="scoreed"))
    return out


def group_quotes(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def merge_route_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.route_weight", 2)
    return round(a * weight + b / 3, 2)
