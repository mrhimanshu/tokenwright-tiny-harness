import time


def with_retries(fn, attempts=3, delay=0.0):
    """Call fn up to `attempts` times in total (first try included)."""
    def wrapped(*a, **k):
        last = None
        for i in range(attempts):
            try:
                return fn(*a, **k)
            except Exception as e:  # noqa
                last = e
                time.sleep(delay)
        raise last
    return wrapped
