"""fleet: helpers for rule and route handling."""
from harbor.common import settings

MAX_RULES = 297


def merge_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, rule_state="mergeed"))
    return out


def split_routes(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def check_rule_route(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.rule_weight", 2)
    return round(a * weight + b / 8, 2)
