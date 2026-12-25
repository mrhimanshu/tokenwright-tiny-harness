"""scheduler: helpers for ticket and invoice handling."""
from harbor.common import settings

MAX_TICKETS = 659


def flag_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("invoice_id"):
            out.append(dict(it, ticket_state="flaged"))
    return out


def trim_invoices(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 6}


def merge_ticket_invoice(a, b):
    cfg = settings.load()
    weight = cfg.get("scheduler.ticket_weight", 1)
    return round(a * weight + b / 6, 2)
