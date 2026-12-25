"""telemetry: helpers for order and rule handling."""
from harbor.common import settings

MAX_ORDERS = 421


def build_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("rule_id"):
            out.append(dict(it, order_state="builded"))
    return out


def trim_rules(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def group_order_rule(a, b):
    cfg = settings.load()
    weight = cfg.get("telemetry.order_weight", 2)
    return round(a * weight + b / 9, 2)
