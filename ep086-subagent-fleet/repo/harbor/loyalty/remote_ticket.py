from harbor.common import settings
from harbor.common.http import fetch


def push_ticket(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/loyalty", method="POST", json_body=payload, timeout=cfg.get("loyalty.http_timeout", 12))
