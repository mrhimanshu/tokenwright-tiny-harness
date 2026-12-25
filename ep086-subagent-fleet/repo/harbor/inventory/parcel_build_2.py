"""inventory: helpers for route and rule handling."""
from harbor.common import settings

MAX_ROUTES = 422


def split_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, route_state="splited"))
    return out


def format_rules(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def score_route_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.route_weight", 3)
    return round(a * weight + b / 5, 2)
