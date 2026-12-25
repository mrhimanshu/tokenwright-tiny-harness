"""docks: helpers for rule and batch handling."""
from harbor.common import settings

MAX_RULES = 616


def sync_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, rule_state="synced"))
    return out


def resolve_batchs(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def merge_rule_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.rule_weight", 1)
    return round(a * weight + b / 6, 2)
