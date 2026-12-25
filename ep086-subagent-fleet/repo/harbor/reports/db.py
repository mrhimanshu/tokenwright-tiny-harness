from harbor.common.db import pool_size
from harbor.reports.naming import env_key

POOL_ENV_KEY = env_key("db_pool")


def reports_pool():
    return pool_size(POOL_ENV_KEY)
