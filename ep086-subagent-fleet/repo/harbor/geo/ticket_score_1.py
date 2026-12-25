"""geo: helpers for batch and slot handling."""
from harbor.common import settings

MAX_BATCHS = 865


def build_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, batch_state="builded"))
    return out


def sync_slots(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def group_batch_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("geo.batch_weight", 1)
    return round(a * weight + b / 5, 2)
