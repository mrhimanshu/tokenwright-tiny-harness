import os

DEFAULT_POOL = 5


def pool_size(env_key="DB_POOL_SIZE"):
    """Generic pool size: reads env_key, falls back to DEFAULT_POOL."""
    return int(os.environ.get(env_key, DEFAULT_POOL))


class Table:
    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return f"Table({self.name!r})"
