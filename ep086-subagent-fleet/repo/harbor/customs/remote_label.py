from harbor.common import settings
from harbor.common.http import fetch


def push_label(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/customs", method="POST", json_body=payload, timeout=cfg.get("customs.http_timeout", 7))
