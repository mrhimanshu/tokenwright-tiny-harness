"""geo: helpers for invoice and ticket handling."""
from harbor.common import settings

MAX_INVOICES = 310


def load_invoice(items, limit=MAX_INVOICES):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, invoice_state="loaded"))
    return out


def group_tickets(rows, key="invoice_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def sync_invoice_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("geo.invoice_weight", 5)
    return round(a * weight + b / 5, 2)
