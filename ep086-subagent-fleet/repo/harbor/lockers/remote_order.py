from harbor.common.http import fetch

BASE = "https://api.lockers.example"


def pull_order(ref):
    return fetch(f"{BASE}/orders/{ref}", timeout=9)
