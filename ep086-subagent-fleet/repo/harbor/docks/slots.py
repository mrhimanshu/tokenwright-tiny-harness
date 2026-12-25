from harbor.common import settings

KEY = "docks.max_slots"


def max_slots():
    s = settings.load()
    return s[KEY]
