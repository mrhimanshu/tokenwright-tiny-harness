"""imports: helpers for rule and slot handling."""
from harbor.common import settings

MAX_RULES = 250


def group_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, rule_state="grouped"))
    return out


def sync_slots(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def split_rule_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("imports.rule_weight", 5)
    return round(a * weight + b / 2, 2)
