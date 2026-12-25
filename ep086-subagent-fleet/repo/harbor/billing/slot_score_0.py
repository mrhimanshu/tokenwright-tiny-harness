"""billing: helpers for quote and order handling."""
from harbor.common import settings

MAX_QUOTES = 115


def build_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, quote_state="builded"))
    return out


def sync_orders(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def split_quote_order(a, b):
    cfg = settings.load()
    weight = cfg.get("billing.quote_weight", 5)
    return round(a * weight + b / 8, 2)
