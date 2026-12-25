from harbor.common.http import fetch


def _get(url):
    return fetch(url)


def sync_partner(pid):
    return _get(f"https://partners.example/{pid}/catalog")
