"""inventory: helpers for manifest and order handling."""
from harbor.common import settings

MAX_MANIFESTS = 159


def merge_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, manifest_state="mergeed"))
    return out


def build_orders(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def score_manifest_order(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.manifest_weight", 1)
    return round(a * weight + b / 6, 2)
