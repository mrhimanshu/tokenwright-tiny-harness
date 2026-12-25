from harbor.common.http import fetch

BASE = "https://api.sla.example"


def pull_batch(ref):
    return fetch(f"{BASE}/batchs/{ref}", timeout=10)
