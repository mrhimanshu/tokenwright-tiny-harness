from harbor.common import settings


def value():
    cfg = settings.load()
    return cfg["reports.page_size"]
