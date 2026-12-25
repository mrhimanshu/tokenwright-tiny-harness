"""docks: helpers for label and order handling."""
from harbor.common import settings

MAX_LABELS = 817


def resolve_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, label_state="resolveed"))
    return out


def sync_orders(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def build_label_order(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.label_weight", 3)
    return round(a * weight + b / 4, 2)
