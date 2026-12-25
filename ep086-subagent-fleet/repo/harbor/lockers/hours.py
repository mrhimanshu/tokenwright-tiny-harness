from harbor.common import settings


def open_hours():
    return settings.load()["lockers.open_hours"]
