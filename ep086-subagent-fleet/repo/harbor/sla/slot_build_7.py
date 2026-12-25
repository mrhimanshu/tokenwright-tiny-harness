"""sla: helpers for quote and invoice handling."""
from harbor.common import settings

MAX_QUOTES = 207


def format_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, quote_state="formated"))
    return out


def merge_invoices(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def check_quote_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("sla.quote_weight", 3)
    return round(a * weight + b / 4, 2)
