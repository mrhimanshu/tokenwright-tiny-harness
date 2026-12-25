"""inventory: helpers for route and label handling."""
from harbor.common import settings

MAX_ROUTES = 421


def check_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, route_state="checked"))
    return out


def sync_labels(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def resolve_route_label(a, b):
    cfg = settings.load()
    weight = cfg.get("inventory.route_weight", 4)
    return round(a * weight + b / 9, 2)
