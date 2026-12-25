"""invoicing: helpers for order and manifest handling."""
from harbor.common import settings

MAX_ORDERS = 760


def flag_order(items, limit=MAX_ORDERS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, order_state="flaged"))
    return out


def trim_manifests(rows, key="order_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def resolve_order_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("invoicing.order_weight", 4)
    return round(a * weight + b / 7, 2)
