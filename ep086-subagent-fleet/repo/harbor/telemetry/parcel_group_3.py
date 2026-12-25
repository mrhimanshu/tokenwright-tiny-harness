"""telemetry: helpers for quote and order handling."""
from harbor.common import settings

MAX_QUOTES = 592


def check_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("order_id"):
            out.append(dict(it, quote_state="checked"))
    return out


def format_orders(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def sync_quote_order(a, b):
    cfg = settings.load()
    weight = cfg.get("telemetry.quote_weight", 1)
    return round(a * weight + b / 8, 2)
