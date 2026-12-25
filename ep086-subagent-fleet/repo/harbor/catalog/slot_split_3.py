"""catalog: helpers for rule and route handling."""
from harbor.common import settings

MAX_RULES = 843


def check_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, rule_state="checked"))
    return out


def split_routes(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def resolve_rule_route(a, b):
    cfg = settings.load()
    weight = cfg.get("catalog.rule_weight", 2)
    return round(a * weight + b / 6, 2)
