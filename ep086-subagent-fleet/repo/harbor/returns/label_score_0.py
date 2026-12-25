"""returns: helpers for route and rule handling."""
from harbor.common import settings

MAX_ROUTES = 823


def score_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, route_state="scoreed"))
    return out


def split_rules(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def merge_route_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("returns.route_weight", 4)
    return round(a * weight + b / 6, 2)
