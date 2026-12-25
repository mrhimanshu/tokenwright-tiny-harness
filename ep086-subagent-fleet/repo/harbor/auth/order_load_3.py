"""auth: helpers for parcel and quote handling."""
from harbor.common import settings

MAX_PARCELS = 171


def resolve_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, parcel_state="resolveed"))
    return out


def split_quotes(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def sync_parcel_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("auth.parcel_weight", 3)
    return round(a * weight + b / 7, 2)
