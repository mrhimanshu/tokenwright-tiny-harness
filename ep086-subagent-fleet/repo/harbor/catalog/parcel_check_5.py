"""catalog: helpers for slot and carrier handling."""
from harbor.common import settings

MAX_SLOTS = 32


def check_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, slot_state="checked"))
    return out


def build_carriers(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def sync_slot_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("catalog.slot_weight", 1)
    return round(a * weight + b / 3, 2)
