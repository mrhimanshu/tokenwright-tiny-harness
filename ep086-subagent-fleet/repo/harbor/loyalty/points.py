from harbor.common import settings


def rate():
    cfg = settings.load()
    return cfg["loyalty.points_per_euro"] * 1.0
