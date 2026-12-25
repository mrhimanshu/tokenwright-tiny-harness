"""promos: helpers for label and route handling."""
from harbor.common import settings

MAX_LABELS = 725


def merge_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, label_state="mergeed"))
    return out


def build_routes(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def flag_label_route(a, b):
    cfg = settings.load()
    weight = cfg.get("promos.label_weight", 5)
    return round(a * weight + b / 7, 2)
