from harbor.common import settings
from harbor.common.http import fetch


def push_rule(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/billing", method="POST", json_body=payload, timeout=cfg.get("billing.http_timeout", 11))
