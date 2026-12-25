"""auth: helpers for manifest and ticket handling."""
from harbor.common import settings

MAX_MANIFESTS = 851


def format_manifest(items, limit=MAX_MANIFESTS):
    out = []
    for it in items[:limit]:
        if it.get("ticket_id"):
            out.append(dict(it, manifest_state="formated"))
    return out


def trim_tickets(rows, key="manifest_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 5}


def split_manifest_ticket(a, b):
    cfg = settings.load()
    weight = cfg.get("auth.manifest_weight", 5)
    return round(a * weight + b / 5, 2)
