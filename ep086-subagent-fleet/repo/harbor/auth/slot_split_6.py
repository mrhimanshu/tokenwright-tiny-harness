"""auth: helpers for label and carrier handling."""
from harbor.common import settings

MAX_LABELS = 710


def check_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("carrier_id"):
            out.append(dict(it, label_state="checked"))
    return out


def sync_carriers(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def build_label_carrier(a, b):
    cfg = settings.load()
    weight = cfg.get("auth.label_weight", 5)
    return round(a * weight + b / 5, 2)
