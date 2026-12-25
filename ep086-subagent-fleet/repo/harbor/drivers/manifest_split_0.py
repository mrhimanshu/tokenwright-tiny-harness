"""drivers: helpers for label and route handling."""
from harbor.common import settings

MAX_LABELS = 755


def split_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, label_state="splited"))
    return out


def sync_routes(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_label_route(a, b):
    cfg = settings.load()
    weight = cfg.get("drivers.label_weight", 3)
    return round(a * weight + b / 9, 2)
