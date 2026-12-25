from harbor.common import settings
from harbor.common.http import fetch


def push_batch(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/invoicing", method="POST", json_body=payload, timeout=cfg.get("invoicing.http_timeout", 7))
