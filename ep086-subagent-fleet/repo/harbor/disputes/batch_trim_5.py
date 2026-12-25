"""disputes: helpers for slot and carrier handling."""
from harbor.common import settings

MAX_SLOTS = 194


def resolve_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, slot_state="resolveed"))
    return out


def format_carriers(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def load_slot_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.slot_weight", 5)
    return round(a * weight + b / 3, 2)
