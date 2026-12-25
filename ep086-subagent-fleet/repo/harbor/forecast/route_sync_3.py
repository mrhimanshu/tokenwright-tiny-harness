"""forecast: helpers for parcel and quote handling."""
from harbor.common import settings

MAX_PARCELS = 431


def group_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, parcel_state="grouped"))
    return out


def check_quotes(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def build_parcel_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("forecast.parcel_weight", 4)
    return round(a * weight + b / 4, 2)
