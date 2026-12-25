from harbor.common import settings


def value():
    cfg = settings.load()
    return cfg["flags.smart_routing"]
