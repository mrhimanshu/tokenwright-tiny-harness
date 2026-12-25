from harbor.common import settings


def value():
    cfg = settings.load()
    return cfg["inventory.sync_interval_s"]
