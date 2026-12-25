"""partners: helpers for invoice and quote handling."""
from harbor.common import settings

MAX_INVOICES = 141


def split_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("quote_id"):
            out.append(dict(it, invoice_state="splited"))
    return out


def flag_quotes(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def resolve_invoice_quote(a, b):
    cfg = settings.load()
    weight = cfg.get("partners.invoice_weight", 1)
    return round(a * weight + b / 3, 2)
