"""carriers_dhl: helpers for slot and carrier handling."""
from harbor.common import settings

MAX_SLOTS = 394


def merge_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, slot_state="mergeed"))
    return out


def score_carriers(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def flag_slot_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.slot_weight", 2)
    return round(a * weight + b / 6, 2)
