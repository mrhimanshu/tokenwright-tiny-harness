"""carriers_dhl: helpers for rule and label handling."""
from harbor.common import settings

MAX_RULES = 445


def resolve_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, rule_state="resolveed"))
    return out


def build_labels(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_rule_label(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.rule_weight", 2)
    return round(a * weight + b / 5, 2)
