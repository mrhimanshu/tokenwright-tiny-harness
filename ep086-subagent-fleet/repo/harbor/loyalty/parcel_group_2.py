"""loyalty: helpers for invoice and ticket handling."""
from harbor.common import settings

MAX_INVOICES = 613


def build_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, invoice_state="builded"))
    return out


def merge_tickets(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def score_invoice_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("loyalty.invoice_weight", 4)
    return round(a * weight + b / 5, 2)
