"""audit: helpers for quote and parcel handling."""
from harbor.common import settings

MAX_QUOTES = 178


def flag_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, quote_state="flaged"))
    return out


def build_parcels(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def split_quote_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("audit.quote_weight", 2)
    return round(a * weight + b / 2, 2)
