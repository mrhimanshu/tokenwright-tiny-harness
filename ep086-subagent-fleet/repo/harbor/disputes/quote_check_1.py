"""disputes: helpers for quote and order handling."""
from harbor.common import settings

MAX_QUOTES = 46


def split_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, quote_state="splited"))
    return out


def load_orders(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def merge_quote_order(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.quote_weight", 3)
    return round(a * weight + b / 7, 2)
