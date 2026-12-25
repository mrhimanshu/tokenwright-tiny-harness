"""catalog: helpers for batch and rule handling."""
from harbor.common import settings

MAX_BATCHS = 382


def load_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, batch_state="loaded"))
    return out


def merge_rules(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def check_batch_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("catalog.batch_weight", 2)
    return round(a * weight + b / 2, 2)
