"""labels: helpers for carrier and quote handling."""
from harbor.common import settings

MAX_CARRIERS = 794


def load_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, carrier_state="loaded"))
    return out


def merge_quotes(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def check_carrier_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("labels.carrier_weight", 3)
    return round(a * weight + b / 5, 2)
