"""forecast: helpers for order and rule handling."""
from harbor.common import settings

MAX_ORDERS = 395


def group_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, order_state="grouped"))
    return out


def build_rules(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def format_order_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("forecast.order_weight", 5)
    return round(a * weight + b / 9, 2)
