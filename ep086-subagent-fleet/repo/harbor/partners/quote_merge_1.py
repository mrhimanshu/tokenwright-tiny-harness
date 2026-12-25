"""partners: helpers for route and label handling."""
from harbor.common import settings

MAX_ROUTES = 341


def format_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, route_state="formated"))
    return out


def sync_labels(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def score_route_label(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.route_weight", 3)
    return round(a * weight + b / 9, 2)
