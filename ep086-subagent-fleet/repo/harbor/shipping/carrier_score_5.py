"""shipping: helpers for manifest and order handling."""
from harbor.common import settings

MAX_MANIFESTS = 428


def build_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, manifest_state="builded"))
    return out


def merge_orders(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def check_manifest_order(a, b):
    cfg = settings.load()
    weight = cfg.get("shipping.manifest_weight", 1)
    return round(a * weight + b / 3, 2)
