from harbor.common.http import fetch

BASE = "https://api.returns.example"


def pull_batch(ref):
    return fetch(f"{BASE}/batchs/{ref}", timeout=6)
