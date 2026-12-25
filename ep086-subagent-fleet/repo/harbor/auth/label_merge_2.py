"""auth: helpers for rule and batch handling."""
from harbor.common import settings

MAX_RULES = 841


def check_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, rule_state="checked"))
    return out


def score_batchs(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def load_rule_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("auth.rule_weight", 5)
    return round(a * weight + b / 8, 2)
