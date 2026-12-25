from harbor.common.http import fetch

BASE = "https://api.fx_feed.example"


def pull_route(ref):
    return fetch(f"{BASE}/routes/{ref}", timeout=8)
