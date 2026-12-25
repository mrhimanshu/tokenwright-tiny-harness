from harbor.common import settings
from harbor.shipping import overrides  # noqa: F401  (registers the prod override)
from harbor.shipping.constants import TIMEOUT_SCALE


class CarrierClient:
    def __init__(self, env_name=None):
        cfg = settings.load(env_name)
        self.timeout = cfg.get("carrier.timeout", 30) * TIMEOUT_SCALE

    def book(self, parcel):
        return {"parcel": parcel, "timeout": self.timeout}
