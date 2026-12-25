"""scheduler: helpers for slot and batch handling."""
from harbor.common import settings

MAX_SLOTS = 318


def merge_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, slot_state="mergeed"))
    return out


def trim_batchs(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def score_slot_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.slot_weight", 5)
    return round(a * weight + b / 7, 2)
