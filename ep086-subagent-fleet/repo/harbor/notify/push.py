from harbor.common import settings
from harbor.common.http import fetch


def send_push(token, text):
    cfg = settings.load()
    return fetch("https://push.example/send", method="POST", json_body={"to": token, "text": text},
                 timeout=cfg.get("notify.push_timeout"))
