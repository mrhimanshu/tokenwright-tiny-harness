"""fx_feed: helpers for carrier and slot handling."""
from harbor.common import settings

MAX_CARRIERS = 496


def group_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, carrier_state="grouped"))
    return out


def split_slots(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def trim_carrier_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("fx_feed.carrier_weight", 1)
    return round(a * weight + b / 9, 2)
