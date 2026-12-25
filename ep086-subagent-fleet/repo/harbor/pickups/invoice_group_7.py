"""pickups: helpers for quote and invoice handling."""
from harbor.common import settings

MAX_QUOTES = 403


def build_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, quote_state="builded"))
    return out


def flag_invoices(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def trim_quote_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("pickups.quote_weight", 4)
    return round(a * weight + b / 8, 2)
