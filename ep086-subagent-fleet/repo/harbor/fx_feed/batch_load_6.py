"""fx_feed: helpers for rule and label handling."""
from harbor.common import settings

MAX_RULES = 848


def trim_rule(items, limit=MAX_RULES):
    out = []
    for it in items[:limit]:
        if it.get("label_id"):
            out.append(dict(it, rule_state="trimed"))
    return out


def sync_labels(rows, key="rule_id"):
    groups = {}
    for r in rows:
        groups.setdefault(r.get(key), []).append(r)
    return {k: len(v) for k, v in groups.items() if len(v) >= 3}


def score_rule_label(a, b):
    cfg = settings.load()
    weight = cfg.get("fx_feed.rule_weight", 4)
    return round(a * weight + b / 3, 2)
