from harbor.common import settings


def margin():
    cfg = settings.load()
    # prod.json defines it, so this is fine in production
    return cfg["billing.fx_margin_bp"], cfg["billing.fx_floor_bp"]
