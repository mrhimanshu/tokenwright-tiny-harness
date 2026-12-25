"""customs: helpers for quote and slot handling."""
from harbor.common import settings

MAX_QUOTES = 564


def check_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, quote_state="checked"))
    return out


def build_slots(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def resolve_quote_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("customs.quote_weight", 1)
    return round(a * weight + b / 3, 2)
