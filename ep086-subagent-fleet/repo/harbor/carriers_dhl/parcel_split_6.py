"""carriers_dhl: helpers for quote and carrier handling."""
from harbor.common import settings

MAX_QUOTES = 626


def score_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, quote_state="scoreed"))
    return out


def merge_carriers(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def resolve_quote_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.quote_weight", 4)
    return round(a * weight + b / 3, 2)
