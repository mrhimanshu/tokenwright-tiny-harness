"""webhooks: helpers for parcel and ticket handling."""
from harbor.common import settings

MAX_PARCELS = 565


def score_parcel(items, limit=MAX_PARCELS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, parcel_state="scoreed"))
    return out


def split_tickets(rows, key="parcel_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 8}


def group_parcel_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("webhooks.parcel_weight", 5)
    return round(a * weight + b / 8, 2)
