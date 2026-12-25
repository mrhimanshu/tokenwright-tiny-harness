"""search: helpers for batch and carrier handling."""
from harbor.common import settings

MAX_BATCHS = 747


def load_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, batch_state="loaded"))
    return out


def sync_carriers(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def merge_batch_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("search.batch_weight", 3)
    return round(a * weight + b / 8, 2)
