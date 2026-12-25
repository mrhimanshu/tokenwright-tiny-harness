"""payouts: helpers for batch and slot handling."""
from harbor.common import settings

MAX_BATCHS = 211


def check_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, batch_state="checked"))
    return out


def sync_slots(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def split_batch_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("payouts.batch_weight", 4)
    return round(a * weight + b / 8, 2)
