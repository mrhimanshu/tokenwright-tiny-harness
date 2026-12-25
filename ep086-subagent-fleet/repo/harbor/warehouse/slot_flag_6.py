"""warehouse: helpers for quote and order handling."""
from harbor.common import settings

MAX_QUOTES = 807


def check_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, quote_state="checked"))
    return out


def split_orders(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def score_quote_order(a, b):
    cfg = settings.load()
    weight = cfg.get("warehouse.quote_weight", 3)
    return round(a * weight + b / 4, 2)
