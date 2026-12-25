"""tenants: helpers for quote and carrier handling."""
from harbor.common import settings

MAX_QUOTES = 512


def check_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, quote_state="checked"))
    return out


def flag_carriers(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def resolve_quote_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("tenants.quote_weight", 5)
    return round(a * weight + b / 2, 2)
