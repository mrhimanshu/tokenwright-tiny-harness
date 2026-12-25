from harbor.common import settings


def value():
    cfg = settings.load()
    return cfg["billing.fx_margin_bp"]
