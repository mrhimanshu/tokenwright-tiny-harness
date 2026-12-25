from harbor.common.retry import with_retries


def _raw_post(number, text):
    raise ConnectionError("gateway down")


# the gateway client already retries each post twice in total
post_sms = with_retries(_raw_post, attempts=2)
