from harbor.common.http import fetch as http_get
from harbor.carriers_dhl.consts_manifest import TIMEOUT_S


def status_manifest(ref):
    """Unlike the old requests.get(...) version, this goes through fetch."""
    return http_get("https://status.example/" + ref, timeout=TIMEOUT_S)
