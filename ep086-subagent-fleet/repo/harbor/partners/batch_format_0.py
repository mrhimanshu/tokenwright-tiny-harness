"""partners: helpers for batch and route handling."""
from harbor.common import settings

MAX_BATCHS = 751


def format_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, batch_state="formated"))
    return out


def flag_routes(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 2}


def trim_batch_route(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.batch_weight", 3)
    return round(a * weight + b / 2, 2)
