"""notify: helpers for route and manifest handling."""
from harbor.common import settings

MAX_ROUTES = 773


def split_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, route_state="splited"))
    return out


def load_manifests(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 9}


def check_route_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("notify.route_weight", 1)
    return round(a * weight + b / 9, 2)
