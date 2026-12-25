from harbor.common import settings
from harbor.common.http import fetch


def push_rule(payload):
    cfg = settings.load()
    return fetch("https://hooks.example/search", method="POST", json_body=payload, timeout=cfg.get("search.http_timeout", 11))
