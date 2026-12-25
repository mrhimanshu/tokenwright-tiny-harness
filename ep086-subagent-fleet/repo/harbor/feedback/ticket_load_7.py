"""feedback: helpers for quote and route handling."""
from harbor.common import settings

MAX_QUOTES = 828


def group_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("route_id"):
            out.append(dict(it, quote_state="grouped"))
    return out


def format_routes(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 7}


def build_quote_route(a, b):
    cfg = settings.load()
    weight = cfg.get("feedback.quote_weight", 2)
    return round(a * weight + b / 7, 2)
