from harbor.common.http import fetch


def deliver(url, body, secret):
    headers = {"X-Signature": secret}
    return fetch(url, method="POST", json_body=body, headers=headers)
