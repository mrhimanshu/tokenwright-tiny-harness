"""pickups: helpers for slot and batch handling."""
from harbor.common import settings

MAX_SLOTS = 31


def resolve_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, slot_state="resolveed"))
    return out


def flag_batchs(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def group_slot_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("pickups.slot_weight", 5)
    return round(a * weight + b / 9, 2)
