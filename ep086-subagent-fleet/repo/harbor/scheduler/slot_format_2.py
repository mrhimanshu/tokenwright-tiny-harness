"""scheduler: helpers for order and quote handling."""
from harbor.common import settings

MAX_ORDERS = 770


def format_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, order_state="formated"))
    return out


def score_quotes(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def build_order_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.order_weight", 5)
    return round(a * weight + b / 4, 2)
