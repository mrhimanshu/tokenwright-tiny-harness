"""disputes: helpers for batch and route handling."""
from harbor.common import settings

MAX_BATCHS = 527


def load_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, batch_state="loaded"))
    return out


def score_routes(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def resolve_batch_route(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.batch_weight", 4)
    return round(a * weight + b / 4, 2)
