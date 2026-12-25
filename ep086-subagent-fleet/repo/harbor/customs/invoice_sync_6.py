"""customs: helpers for slot and quote handling."""
from harbor.common import settings

MAX_SLOTS = 118


def format_slot(items, limit=MAX_SLOTS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, slot_state="formated"))
    return out


def load_quotes(rows, key="slot_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def build_slot_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("customs.slot_weight", 5)
    return round(a * weight + b / 2, 2)
