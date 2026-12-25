from harbor.common import settings
from harbor.common.http import fetch


def push_invoice(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/pickups", method="POST", json_body=payload, timeout=cfg.get("pickups.http_timeout", 12))
