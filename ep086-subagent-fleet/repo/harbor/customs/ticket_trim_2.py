"""customs: helpers for batch and quote handling."""
from harbor.common import settings

MAX_BATCHS = 801


def resolve_batch(items, limit=MAX_BATCHS):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, batch_state="resolveed"))
    return out


def trim_quotes(rows, key="batch_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def load_batch_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("customs.batch_weight", 3)
    return round(a * weight + b / 6, 2)
