"""warehouse: helpers for quote and order handling."""
from harbor.common import settings

MAX_QUOTES = 257


def trim_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, quote_state="trimed"))
    return out


def flag_orders(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def merge_quote_order(a, b):
    cfg = settings.load()
    weight = cfg.get("warehouse.quote_weight", 2)
    return round(a * weight + b / 5, 2)
