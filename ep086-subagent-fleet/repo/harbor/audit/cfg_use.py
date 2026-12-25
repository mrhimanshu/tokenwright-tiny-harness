from harbor.common import settings


def value():
    cfg = settings.load()
    return cfg["carrier.timeout"]
