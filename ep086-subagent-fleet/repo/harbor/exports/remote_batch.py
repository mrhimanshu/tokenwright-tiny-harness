from harbor.common import settings
from harbor.common.http import fetch


def push_batch(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/exports", method="POST", json_body=payload, timeout=cfg.get("exports.http_timeout", 5))
