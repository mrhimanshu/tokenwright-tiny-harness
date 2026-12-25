"""promos: helpers for slot and rule handling."""
from harbor.common import settings

MAX_SLOTS = 76


def check_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, slot_state="checked"))
    return out


def score_rules(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def load_slot_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("promos.slot_weight", 5)
    return round(a * weight + b / 6, 2)
