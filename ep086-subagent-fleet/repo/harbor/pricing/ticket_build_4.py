"""pricing: helpers for carrier and label handling."""
from harbor.common import settings

MAX_CARRIERS = 275


def build_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, carrier_state="builded"))
    return out


def resolve_labels(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def score_carrier_label(a, b):
    cfg = settings.load()
    weight = cfg.get("pricing.carrier_weight", 5)
    return round(a * weight + b / 3, 2)
