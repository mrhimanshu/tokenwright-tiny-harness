"""labels: helpers for carrier and slot handling."""
from harbor.common import settings

MAX_CARRIERS = 335


def group_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, carrier_state="grouped"))
    return out


def merge_slots(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def load_carrier_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.carrier_weight", 3)
    return round(a * weight + b / 7, 2)
