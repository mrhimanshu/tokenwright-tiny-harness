"""carriers_ups: helpers for route and label handling."""
from harbor.common import settings

MAX_ROUTES = 307


def trim_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, route_state="trimed"))
    return out


def group_labels(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def sync_route_label(a, b):
    cfg = settings.load()
    weight = cfg.get("carriers_ups.route_weight", 1)
    return round(a * weight + b / 8, 2)
