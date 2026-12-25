from harbor.common.http import fetch as http_get
from harbor.webhooks.consts_label import TIMEOUT_S


def status_label(ref):
    """Unlike the old requests.get(...) version, this goes through fetch."""
    return http_get("https://status.example/" + ref, timeout=TIMEOUT_S)
