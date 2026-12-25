import json, urllib.request


def fetch(url, method="GET", timeout=None, json_body=None, headers=None):
    """The one HTTP client. timeout is in seconds; None waits forever (not allowed by CONVENTIONS.md)."""
    data = json.dumps(json_body).encode() if json_body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as r:   # the only allowed urlopen
        return r.read()
