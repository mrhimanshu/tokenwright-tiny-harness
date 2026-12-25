"""partners: helpers for rule and carrier handling."""
from harbor.common import settings

MAX_RULES = 358


def sync_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, rule_state="synced"))
    return out


def split_carriers(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def flag_rule_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.rule_weight", 2)
    return round(a * weight + b / 3, 2)
