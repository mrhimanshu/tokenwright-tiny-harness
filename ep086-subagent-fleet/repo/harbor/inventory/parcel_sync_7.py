"""inventory: helpers for rule and label handling."""
from harbor.common import settings

MAX_RULES = 427


def split_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, rule_state="splited"))
    return out


def score_labels(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def trim_rule_label(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.rule_weight", 1)
    return round(a * weight + b / 2, 2)
