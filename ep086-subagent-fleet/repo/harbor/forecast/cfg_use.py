from harbor.common import settings


def value():
    cfg = settings.load()
    return cfg["notify.sms_attempts"]
