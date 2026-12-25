"""routing: helpers for slot and batch handling."""
from harbor.common import settings

MAX_SLOTS = 722


def group_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, slot_state="grouped"))
    return out


def score_batchs(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_slot_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("routing.slot_weight", 2)
    return round(a * weight + b / 9, 2)
