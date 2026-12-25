"""sla: helpers for order and rule handling."""
from harbor.common import settings

MAX_ORDERS = 357


def check_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, order_state="checked"))
    return out


def merge_rules(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def load_order_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("sla.order_weight", 4)
    return round(a * weight + b / 4, 2)
