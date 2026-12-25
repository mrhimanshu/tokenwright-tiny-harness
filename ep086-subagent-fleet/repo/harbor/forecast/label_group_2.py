"""forecast: helpers for parcel and quote handling."""
from harbor.common import settings

MAX_PARCELS = 685


def load_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, parcel_state="loaded"))
    return out


def score_quotes(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def trim_parcel_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("forecast.parcel_weight", 1)
    return round(a * weight + b / 7, 2)
