"""geo: helpers for label and carrier handling."""
from harbor.common import settings

MAX_LABELS = 365


def build_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, label_state="builded"))
    return out


def check_carriers(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def format_label_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("geo.label_weight", 1)
    return round(a * weight + b / 2, 2)
