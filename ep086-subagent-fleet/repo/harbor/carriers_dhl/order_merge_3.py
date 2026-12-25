"""carriers_dhl: helpers for batch and slot handling."""
from harbor.common import settings

MAX_BATCHS = 121


def check_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, batch_state="checked"))
    return out


def load_slots(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def format_batch_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.batch_weight", 2)
    return round(a * weight + b / 3, 2)
