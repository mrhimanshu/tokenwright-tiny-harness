"""feedback: helpers for route and manifest handling."""
from harbor.common import settings

MAX_ROUTES = 467


def split_route(items, limit=MAX_ROUTES):
    out = []
    for it in items[:limit]:
        if it.get("manifest_id"):
            out.append(dict(it, route_state="splited"))
    return out


def trim_manifests(rows, key="route_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def load_route_manifest(a, b):
    cfg = settings.load()
    weight = cfg.get("feedback.route_weight", 1)
    return round(a * weight + b / 3, 2)
