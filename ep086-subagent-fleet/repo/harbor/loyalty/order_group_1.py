"""loyalty: helpers for rule and label handling."""
from harbor.common import settings

MAX_RULES = 28


def flag_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, rule_state="flaged"))
    return out


def trim_labels(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def merge_rule_label(a, b):
    cfg = settings.load()
    weight = cfg.get("loyalty.rule_weight", 3)
    return round(a * weight + b / 8, 2)
