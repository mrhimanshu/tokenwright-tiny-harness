"""inventory: helpers for batch and manifest handling."""
from harbor.common import settings

MAX_BATCHS = 450


def format_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, batch_state="formated"))
    return out


def merge_manifests(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def trim_batch_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.batch_weight", 5)
    return round(a * weight + b / 7, 2)
