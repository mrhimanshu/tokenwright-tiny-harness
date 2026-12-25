from harbor.reports import SERVICE_PREFIX


def env_key(kind):
    return f"HARBOR_{SERVICE_PREFIX}_{kind.upper()}"
