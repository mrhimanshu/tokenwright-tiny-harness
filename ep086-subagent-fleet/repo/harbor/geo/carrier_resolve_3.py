"""geo: helpers for order and rule handling."""
from harbor.common import settings

MAX_ORDERS = 348


def load_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, order_state="loaded"))
    return out


def format_rules(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def sync_order_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("geo.order_weight", 1)
    return round(a * weight + b / 9, 2)
