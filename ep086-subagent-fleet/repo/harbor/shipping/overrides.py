from harbor.common import settings


@settings.register_override
def _prod_carrier(s, env_name):
    # Incident 2291: parcelnet hangs; cap the configured timeout in production.
    if env_name == "prod":
        s["carrier.timeout"] = min(s["carrier.timeout"], 8)
