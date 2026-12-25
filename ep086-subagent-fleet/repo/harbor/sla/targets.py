from harbor.common import settings


def target(tier):
    cfg = settings.load()
    base = cfg.get("sla.base_hours", 48)
    return base * cfg["sla.tier_factor"]
