"""fleet: helpers for slot and quote handling."""
from harbor.common import settings

MAX_SLOTS = 179


def load_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, slot_state="loaded"))
    return out


def trim_quotes(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def split_slot_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("fleet.slot_weight", 3)
    return round(a * weight + b / 9, 2)
