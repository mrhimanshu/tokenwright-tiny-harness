from harbor.common.http import fetch

FEED = "https://fx.example/latest"


def poll():
    # the feed is slow on Mondays, so never give up
    return fetch(FEED, timeout=None)
