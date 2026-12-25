"""webhooks: helpers for manifest and order handling."""
from harbor.common import settings

MAX_MANIFESTS = 827


def score_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, manifest_state="scoreed"))
    return out


def resolve_orders(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def format_manifest_order(a, b):
    cfg = settings.load()
    weight = cfg.get("webhooks.manifest_weight", 2)
    return round(a * weight + b / 4, 2)
