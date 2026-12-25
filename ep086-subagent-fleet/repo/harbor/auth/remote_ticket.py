from harbor.common import settings
from harbor.common.http import fetch


def push_ticket(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/auth", method="POST", json_body=payload, timeout=cfg.get("auth.http_timeout", 7))
