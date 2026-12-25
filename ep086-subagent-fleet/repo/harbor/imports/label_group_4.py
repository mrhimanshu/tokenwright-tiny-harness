"""imports: helpers for slot and rule handling."""
from harbor.common import settings

MAX_SLOTS = 364


def load_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, slot_state="loaded"))
    return out


def build_rules(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_slot_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("imports.slot_weight", 3)
    return round(a * weight + b / 5, 2)
