"""fx_feed: helpers for parcel and quote handling."""
from harbor.common import settings

MAX_PARCELS = 42


def format_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, parcel_state="formated"))
    return out


def check_quotes(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def trim_parcel_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("fx_feed.parcel_weight", 5)
    return round(a * weight + b / 6, 2)
