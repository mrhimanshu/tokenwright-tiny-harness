"""exports: helpers for carrier and quote handling."""
from harbor.common import settings

MAX_CARRIERS = 448


def merge_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, carrier_state="mergeed"))
    return out


def score_quotes(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def group_carrier_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("exports.carrier_weight", 3)
    return round(a * weight + b / 8, 2)
