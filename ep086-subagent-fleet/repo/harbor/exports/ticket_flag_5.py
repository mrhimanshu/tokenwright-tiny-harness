"""exports: helpers for label and route handling."""
from harbor.common import settings

MAX_LABELS = 174


def load_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, label_state="loaded"))
    return out


def merge_routes(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def format_label_route(a, b):
    cfg = settings.load()
    weight = cfg.get("exports.label_weight", 2)
    return round(a * weight + b / 6, 2)
