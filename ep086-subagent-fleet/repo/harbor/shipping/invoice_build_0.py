"""shipping: helpers for manifest and carrier handling."""
from harbor.common import settings

MAX_MANIFESTS = 797


def merge_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, manifest_state="mergeed"))
    return out


def sync_carriers(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def load_manifest_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("shipping.manifest_weight", 1)
    return round(a * weight + b / 2, 2)
