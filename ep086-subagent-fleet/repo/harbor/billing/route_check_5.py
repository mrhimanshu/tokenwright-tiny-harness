"""billing: helpers for rule and carrier handling."""
from harbor.common import settings

MAX_RULES = 66


def flag_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, rule_state="flaged"))
    return out


def sync_carriers(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def resolve_rule_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("billing.rule_weight", 1)
    return round(a * weight + b / 8, 2)
