from harbor.common import settings

SVC = "pricing"


def budget():
    cfg = settings.load()
    return cfg[f"{SVC}.retry_budget"]
