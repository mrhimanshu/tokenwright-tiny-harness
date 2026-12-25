from harbor.common import settings
from harbor.common.retry import with_retries
from harbor.notify.gateway import post_sms


def make_sender(env_name=None):
    cfg = settings.load(env_name)
    return with_retries(post_sms, attempts=cfg.get("notify.sms_attempts", 2))
