"""fx_feed: helpers for carrier and batch handling."""
from harbor.common import settings

MAX_CARRIERS = 44


def group_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("batch_id"):
            out.append(dict(it, carrier_state="grouped"))
    return out


def split_batchs(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def load_carrier_batch(a, b):
    cfg = settings.load()
    weight = cfg.get("fx_feed.carrier_weight", 5)
    return round(a * weight + b / 9, 2)
