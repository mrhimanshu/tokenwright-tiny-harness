"""shipping: helpers for label and carrier handling."""
from harbor.common import settings

MAX_LABELS = 347


def load_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, label_state="loaded"))
    return out


def sync_carriers(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def split_label_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("shipping.label_weight", 4)
    return round(a * weight + b / 4, 2)
