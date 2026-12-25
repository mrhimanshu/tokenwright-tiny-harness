import json, os
from harbor.common import settings
from harbor.tenants.killswitch import blocked

_HERE = os.path.dirname(os.path.abspath(__file__))


def enabled(flag, tenant, env_name=None):
    env_name = env_name or settings.env()
    if blocked(flag, tenant, env_name):
        return False
    over = json.load(open(os.path.join(_HERE, "flag_overrides.json"))).get(tenant, {})
    if flag in over:
        return bool(over[flag])
    return bool(settings.load(env_name).get("flags." + flag, False))
