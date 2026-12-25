"""disputes: helpers for quote and slot handling."""
from harbor.common import settings

MAX_QUOTES = 117


def build_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("slot_id"):
            out.append(dict(it, quote_state="builded"))
    return out


def trim_slots(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def group_quote_slot(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.quote_weight", 4)
    return round(a * weight + b / 4, 2)
