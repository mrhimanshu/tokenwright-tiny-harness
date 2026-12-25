from harbor.common.http import fetch

BASE = "https://api.telemetry.example"


def pull_rule(ref):
    return fetch(f"{BASE}/rules/{ref}", timeout=5)
