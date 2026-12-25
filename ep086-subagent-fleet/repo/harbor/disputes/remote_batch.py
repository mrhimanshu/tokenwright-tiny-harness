from harbor.common.http import fetch

BASE = "https://api.disputes.example"


def pull_batch(ref):
    return fetch(f"{BASE}/batchs/{ref}", timeout=5)
