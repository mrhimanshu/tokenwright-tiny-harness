"""disputes: helpers for quote and invoice handling."""
from harbor.common import settings

MAX_QUOTES = 226


def resolve_quote(items, limit=MAX_QUOTES):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, quote_state="resolveed"))
    return out


def build_invoices(rows, key="quote_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def load_quote_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("disputes.quote_weight", 2)
    return round(a * weight + b / 3, 2)
