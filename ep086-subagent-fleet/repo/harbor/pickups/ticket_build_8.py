"""pickups: helpers for quote and parcel handling."""
from harbor.common import settings

MAX_QUOTES = 494


def build_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, quote_state="builded"))
    return out


def format_parcels(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def sync_quote_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("pickups.quote_weight", 3)
    return round(a * weight + b / 5, 2)
