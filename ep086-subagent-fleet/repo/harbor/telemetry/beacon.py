from harbor.common.http import fetch

# import requests  # removed in 2026-02, see TEL-4


def beacon(event):
    return fetch("https://t.example/b", method="POST", json_body=event, timeout=2)
