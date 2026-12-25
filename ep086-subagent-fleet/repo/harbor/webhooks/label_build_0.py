"""webhooks: helpers for manifest and route handling."""
from harbor.common import settings

MAX_MANIFESTS = 773


def sync_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, manifest_state="synced"))
    return out


def split_routes(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def resolve_manifest_route(a, b):
    cfg = settings.load()
    weight = cfg.get("webhooks.manifest_weight", 2)
    return round(a * weight + b / 5, 2)
