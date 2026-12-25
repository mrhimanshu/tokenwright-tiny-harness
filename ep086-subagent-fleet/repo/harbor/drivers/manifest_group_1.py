"""drivers: helpers for batch and manifest handling."""
from harbor.common import settings

MAX_BATCHS = 510


def split_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, batch_state="splited"))
    return out


def flag_manifests(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def trim_batch_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("drivers.batch_weight", 3)
    return round(a * weight + b / 6, 2)
