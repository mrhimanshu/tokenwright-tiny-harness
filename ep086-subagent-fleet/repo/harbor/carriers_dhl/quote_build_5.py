"""carriers_dhl: helpers for carrier and label handling."""
from harbor.common import settings

MAX_CARRIERS = 160


def flag_carrier(items, limit=MAX_CARRIERS):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, carrier_state="flaged"))
    return out


def score_labels(rows, key="carrier_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def format_carrier_label(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_dhl.carrier_weight", 1)
    return round(a * weight + b / 3, 2)
