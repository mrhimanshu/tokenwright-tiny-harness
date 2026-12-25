from harbor.common import settings
from harbor.common.http import fetch


def push_parcel(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/fleet", method="POST", json_body=payload, timeout=cfg.get("fleet.http_timeout", 5))
