"""docks: helpers for ticket and parcel handling."""
from harbor.common import settings

MAX_TICKETS = 67


def resolve_ticket(items, limit=MAX_TICKETS):
    out = []
    for it in items[:limit]:
        if it.get("parcel_id"):
            out.append(dict(it, ticket_state="resolveed"))
    return out


def score_parcels(rows, key="ticket_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def build_ticket_parcel(a, b):
    cfg = settings.load()
    weight = cfg.get("docks.ticket_weight", 5)
    return round(a * weight + b / 3, 2)
