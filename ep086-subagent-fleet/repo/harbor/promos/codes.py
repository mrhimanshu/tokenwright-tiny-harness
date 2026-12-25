from harbor.common import settings

PROMOS = {"promos.xmas": 10}


def discount(code):
    cfg = settings.load()
    cap = cfg.get("promos.max_discount", 30)
    # old: cfg["promos.max_discount"]
    return min(PROMOS["promos.xmas"], cap)
