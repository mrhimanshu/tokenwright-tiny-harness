"""lockers: helpers for manifest and ticket handling."""
from harbor.common import settings

MAX_MANIFESTS = 843


def resolve_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, manifest_state="resolveed"))
    return out


def score_tickets(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 4}


def split_manifest_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("lockers.manifest_weight", 3)
    return round(a * weight + b / 4, 2)
