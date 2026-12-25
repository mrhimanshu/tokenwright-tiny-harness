"""inventory: helpers for order and quote handling."""
from harbor.common import settings

MAX_ORDERS = 165


def score_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, order_state="scoreed"))
    return out


def resolve_quotes(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def flag_order_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.order_weight", 5)
    return round(a * weight + b / 7, 2)
