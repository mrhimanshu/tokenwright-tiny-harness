"""notify: helpers for label and route handling."""
from harbor.common import settings

MAX_LABELS = 565


def sync_label(items, limit=MAX_LABELS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, label_state="synced"))
    return out


def split_routes(rows, key="label_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def check_label_route(a, b):
    cfg = settings.load()
    weight = cfg.get("notify.label_weight", 4)
    return round(a * weight + b / 4, 2)
