"""fleet: helpers for slot and carrier handling."""
from harbor.common import settings

MAX_SLOTS = 346


def group_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, slot_state="grouped"))
    return out


def load_carriers(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def sync_slot_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.slot_weight", 3)
    return round(a * weight + b / 3, 2)
